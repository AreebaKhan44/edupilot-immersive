"""Chapter text -> which 3-D model fits, and which sentences carry the key points.

  * TF-IDF cosine (light, no downloads): compares the lesson text with the vocabulary of every model in procedural.CATALOG.
    "animals" text that talks about gills, fins and water -> fish; "three body parts, six legs, antennae" -> ant.
  * TextRank (light): ranks sentences by how central they are in the chapter (PageRank on a TF-IDF similarity graph).
  * Sentence embeddings (accurate, optional): set EDUPILOT_EMBEDDINGS=1 and `pip install sentence-transformers`; the embedding score
    is blended with TF-IDF. Never needed - without it everything above still works offline.

A model is chosen only when the evidence is clear (several distinct model words AND a clear lead over the runner-up), because a
wrong model (a fish in a lesson about plants) is worse than the ordinary concept scene.
"""
import math
import os
import re
from collections import Counter

STOP = set("""a an the and or but if then than that this these those of to in on at by for with from as is are was were be been being it its
into over under about after before between during each other some any all most more less not no yes can could may might will would shall should
do does did done has have had having he she they we you i his her their our your my me them us who whom whose which what when where why how
also very just only such so too up down out off again once here there both few many much own same s t""".split())
WORD = re.compile(r"[a-zA-Z][a-zA-Z\-']+|[\u0600-\u06FF]+")


def stem(w):
    w = w.lower().strip("'-")
    for suf in ("ies", "ing", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokens(text):
    return [stem(w) for w in WORD.findall(text or "") if w.lower() not in STOP and len(w) > 1]


# ------------------------------------------------------------------ TF-IDF index over the model catalog
_INDEX = {}


def _index():
    if _INDEX:
        return _INDEX
    from . import procedural as P
    docs = {k: Counter(tokens(m["words"] + " " + k.replace("_", " "))) for k, m in P.CATALOG.items()}
    N = len(docs)
    df = Counter(t for c in docs.values() for t in c)
    idf = {t: math.log((N + 1) / (df[t] + 1)) + 1.0 for t in df}
    vecs = {}
    for k, c in docs.items():
        v = {t: (1 + math.log(n)) * idf[t] for t, n in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[k] = {t: x / norm for t, x in v.items()}
    _INDEX.update({"idf": idf, "vecs": vecs, "docs": docs})
    return _INDEX


def _query_vec(text, title=""):
    idx = _index(); idf = idx["idf"]
    c = Counter(tokens(text)); c.update({t: n * 3 for t, n in Counter(tokens(title)).items()})      # title words count triple
    v = {t: (1 + math.log(n)) * idf[t] for t, n in c.items() if t in idf}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {t: x / norm for t, x in v.items()}, c


def rank_models(text, title="", subject=None):
    """[(key, score, matched_words)] best first. subject ('science' | 'maths' | 'computing' | 'history' | None) filters the catalog."""
    from . import procedural as P
    idx = _index()
    q, counts = _query_vec(text, title)
    out = []
    for key, vec in idx["vecs"].items():
        meta = P.CATALOG[key]
        if subject and meta["subject"] != subject and not (subject == "science" and meta["subject"] == "computing" and False):
            continue
        score = sum(q.get(t, 0.0) * w for t, w in vec.items())
        hits = sorted(t for t in vec if counts.get(t))
        out.append((key, score, hits))
    out.sort(key=lambda r: -r[1])
    if os.environ.get("EDUPILOT_EMBEDDINGS") == "1":
        out = _blend_embeddings(out, text, title)
    return out


def match_model(text, title="", subject=None, min_hits=3, min_score=0.10, margin=1.25):
    """The one model that clearly fits this text -> {"key", "score", "words"} or None."""
    ranked = rank_models(text, title, subject)
    if not ranked:
        return None
    key, score, hits = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0.0
    anchor_hits = [t for t in hits if t in _anchors(key)]
    if len(hits) < min_hits or score < min_score or not anchor_hits:
        return None
    if second and score < second * margin:
        return None
    return {"key": key, "score": round(score, 3), "words": hits[:8]}


def _anchors(key):
    """The model's own name words (fish, ant, heart, cpu ...): a match needs at least one of them or a close synonym."""
    from . import procedural as P
    first = tokens(P.CATALOG[key]["words"])[:4] + tokens(key.replace("_", " "))
    return set(first)


# ------------------------------------------------------------------ optional embeddings
_EMB = {}


def _blend_embeddings(ranked, text, title):
    try:
        from sentence_transformers import SentenceTransformer, util
        from . import procedural as P
        if "model" not in _EMB:
            _EMB["model"] = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            keys = list(P.CATALOG)
            _EMB["keys"] = keys
            _EMB["vecs"] = _EMB["model"].encode([P.CATALOG[k]["words"] for k in keys], convert_to_tensor=True)
        q = _EMB["model"].encode(f"{title}. {text[:2000]}", convert_to_tensor=True)
        sims = util.cos_sim(q, _EMB["vecs"])[0].tolist()
        emb = dict(zip(_EMB["keys"], sims))
        blended = [(k, 0.5 * s + 0.5 * max(0.0, emb.get(k, 0.0)), h) for k, s, h in ranked]
        blended.sort(key=lambda r: -r[1])
        return blended
    except Exception:  # noqa: BLE001 - not installed / offline: stay with TF-IDF
        return ranked


# ------------------------------------------------------------------ TextRank
def _split(text):
    parts = re.split(r"(?<=[.!?۔])\s+|\n+", text or "")
    return [p.strip() for p in parts if len(p.strip()) > 25]


def textrank(text, n=3, damping=0.85, iters=30):
    """The n most central sentences of the text, in their original order (extractive summary / key points)."""
    sents = _split(text)
    if len(sents) <= n:
        return sents
    toks = [Counter(tokens(s)) for s in sents]
    df = Counter(t for c in toks for t in c)
    N = len(sents)
    vec = []
    for c in toks:
        v = {t: (1 + math.log(k)) * (math.log((N + 1) / (df[t] + 1)) + 1) for t, k in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vec.append({t: x / norm for t, x in v.items()})
    W = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(i + 1, N):
            s = sum(w * vec[j].get(t, 0.0) for t, w in vec[i].items())
            W[i][j] = W[j][i] = s
    out_sum = [sum(row) or 1.0 for row in W]
    pr = [1.0 / N] * N
    for _ in range(iters):
        pr = [(1 - damping) / N + damping * sum(W[j][i] / out_sum[j] * pr[j] for j in range(N) if W[j][i]) for i in range(N)]
    top = sorted(sorted(range(N), key=lambda i: -pr[i])[:n])
    return [sents[i] for i in top]
