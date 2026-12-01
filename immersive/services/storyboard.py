"""Lesson plan generation: text -> scenes (narration, key points, 3D visual spec) + quiz.

Offline heuristic engine always works. If ANTHROPIC_API_KEY is set, llm.llm_plan() is tried first.
Per blueprint s.14: the LLM only drafts; a human reviews before publishing.
"""
import random
import re

from django.conf import settings

from . import diagrams, llm, procedural, topicmatch
from .textproc import is_instruction, keywords, rank_sentences, short_title, split_sections, split_sentences, trim

VISUAL_RULES = {
    # ---- maths for young learners (pre-primary / primary teaching guides): real 3-D scenes you can touch
    "shapes3d": r"\b[23]-?d\b|\b(?:flat|solid|3-?d|2-?d|basic|different) shapes?\b|\bcones?\b|\bcylinders?\b|\bcuboids?\b|\bspheres?\b|\bcubes?\b|pyramids?|flat surface|curved surface|\bovoids?\b|\bdice\b",
    "counting": r"\bcount(?:ing)?\b|numerals?|number names?|abacus|\btally\b|how many|\b1 to (?:9|10)\b|\bnumbers? 1\b|ginti|گنتی",
    "numline": r"sequenc|before and after|\bascending\b|\bdescending\b|number line|comes before|comes after|number comes|\bbefore\b.{0,40}\bafter\b",
    "opposites": r"opposites?|hot and cold|tall and short|fat and thin|up and down|in and out|open and closed|day and night|happy and sad|big and small|big elephant",
    "colours": r"\bcolou?rs?\b|rainbow|vibgyor|primary colou?rs?|shades? of|\brang\b|رنگ",
    "lines": r"straight lines?|curved lines?|slanting|horizontal|vertical|pencil grip|writing patterns?|\btracing\b|sand ?pit",
    "symmetry": r"symmetr|identical halves?|\bhalves\b|identical pair|mirror image|squish paint",
    "oddone": r"odd one|odd item|odd out|\bodd\b.{0,12}\bgroup\b",

    # ---- science (primary): plants, moon, light, water, matter ... each has its own real 3-D scene
    "plant": r"\bplants?\b|\broots?\b|\bstems?\b|\bleaf\b|\bleaves\b|\bflowers?\b|\bseeds?\b|\bfruits?\b|photosynthesis|\bpetals?\b|\bsepals?\b|\btrees?\b|\bshrubs?\b|\bherbs?\b|\bcreepers?\b|پودا|پودے|جڑ|پتے|paudha|paudhe",
    "germination": r"germinat|seedling|sprout|life cycle of a (?:plant|bean)|seeds? (?:need|grow|start)",
    "moon": r"\bmoon\b|lunar|crescent|full moon|new moon|phases? of the (?:moon)|eclipse|چاند|chand|chaand",
    "earthsun": r"day and night|\brotat|revolv|\bseasons?\b|\baxis\b|sunrise|sunset|\btilt|دن اور رات|din aur raat",
    "watercycle": r"water cycle|evaporat|condensat|precipitat|\brain(?:fall)?\b|\bclouds?\b|water vapou?r|بارش|baarish",
    "matter": r"states? of matter|\bsolids?\b|\bliquids?\b|\bgas(?:es)?\b|\bmelt|\bfreez|\bboil|\bparticles?\b|\bmatter\b|\bice\b|\bsteam\b",
    "foodchain": r"food chains?|food webs?|producers?|consumers?|predators?|\bprey\b|herbivores?|carnivores?|omnivores?",
    "light": r"\bshadows?\b|luminous|transparent|translucent|opaque|reflect|\blight\b|torch|\bsunlight\b|rays? of light|روشنی|roshni",
    "magnet": r"magnet|attract|repel|\bpoles?\b|iron filings|compass",
    "animals": r"\banimals?\b|\bmammals?\b|\bbirds?\b|\bfish(?:es)?\b|\breptiles?\b|\binsects?\b|amphibians?|\bpets?\b|domestic|wild animals?|farm animals?|\bhabitats?\b|\bcows?\b|\bdogs?\b|\bcats?\b|\bhens?\b|\bsnakes?\b|butterfl|\bfeathers?\b|\bgills?\b|جانور|حیوان|پرندے|janwar|janwer|parinde",
    "computer": r"\bcomputers?\b|keyboard|\bmouse\b|\bmonitor\b|printer|\bcpu\b|processor|hardware|software|input devices?|output devices?|\bscreen\b|\blaptops?\b|\bspeakers?\b|\busb\b|system unit|کمپیوٹر|keybord",
    # ---- history (teacher's guides): ancient worlds you can walk around
    "stoneage": r"stone age|hunter-?gatherers?|\bcaves?\b|\bhominids?\b|homo (?:erectus|sapiens|habilis)|\bfire\b|flint|hand ?axes?|neolithic|palaeolithic|paleolithic|mesolithic|prehistor|\bfarming\b|\bagricultur|\bnomad|\bbronze\b|\bcopper\b|iron age|smelt|\bmetals?\b",
    "archaeology": r"archaeolog|excavat|artefacts?|artifacts?|fossils?|crop marks?|carbon dating|\bevidence\b|\bsource of history|historians?",
    "earthclock": r"clock analogy|earth.{0,25}(?:formed|began|beginning)|dinosaurs?|million years|evolution|\bice age|extinct|reptiles?|mammals?",
    "egypt": r"egypt|pharaohs?|\bnile\b|pyramids?|mummi|sphinx|hieroglyph|tutankhamun|papyrus|\bmemphis\b|\bthebes\b",
    "mesopotamia": r"fertile crescent|mesopotamia|sumer|babylon|assyria|ziggurats?|tigris|euphrates|cuneiform|hammurabi|\bcity[- ]states?\b",
    "greek": r"\bgreek|athens|athenian|sparta|acropolis|parthenon|minoan|mycenaean|\bcrete\b|olympi|democracy|socrates|plato|aristotle|\btemples?\b",
    "roman": r"\brom(?:e|an|ans)\b|colosseum|amphitheatre|gladiators?|emperors?|\bsenate\b|aqueducts?|legions?|caesar|augustus|\bforum\b",
    "indus": r"\bindus\b|harappa|mohenjo|\bdrains?\b|great bath|granary|\bseals?\b",
    "china": r"\bchina\b|chinese|\bzhou\b|\bqin\b|\bhan\b|great wall|confucius|dynast|\bsilk\b|terracotta",
    "mauryan": r"maurya|asoka|ashoka|buddh|\bstupas?\b|chandragupta|edicts?|\bpillars?\b|\bgupta\b|kushan|kanishka",
    "timeline": r"\b\d{3,4}\s*(?:bc|bce|ad|ce)\b|\b(?:bc|ad)\s*\d{2,4}\b|\bcalendar\b|hijrah|centur(?:y|ies)|\bera\b|\bperiod\b|invaders?|\bempires?\b|\bconquer|\bsufis?m?\b|\bqasim\b|aryans?|scythians?|parthians?|persians?|alexander",
    # ---- subjects with a ready-made 3-D model
    "bits": r"\bbits?\b|\bbytes?\b|binary|kilobyte|megabyte|gigabyte|\bkb\b|\bmb\b|\bgb\b|ones and zeros|0s and 1s|ascii|بٹ|بائٹ|بائنری",
    "solar": r"solar system|planet|orbit|\bsun\b|mercury|venus|\bmars\b|jupiter|saturn|neptune|uranus|galaxy|نظام شمسی|سیار|سورج|suraj|sooraj|sayyar",
    "cell": r"\bcells?\b|nucleus|mitochondri|organelle|membrane|cytoplasm|ribosom|خلیہ|khaliya",
    "atom": r"\batoms?\b|electron|proton|neutron|molecule|chemical|element|compound|ایٹم|zarra",
    "circuit": r"circuit|current|voltage|resistor|battery|electric|bulb|ohm|برقی|بجلی|bijli",
    "dna": r"\bdna\b|\bgenes?\b|chromosome|heredit|genetic|helix|جین",
    "geometry": r"triangle|angle|geometry|polygon|circle|\barea\b|volume|cube|pyramid|cylinder|مثلث|zawiya",
}
FAMILY = {
    "maths": {"shapes3d", "counting", "numline", "opposites", "colours", "lines", "symmetry", "oddone", "geometry"},
    "science": {"plant", "germination", "moon", "earthsun", "watercycle", "matter", "foodchain", "light", "magnet",
                "solar", "cell", "atom", "circuit", "dna", "animals"},
    "history": {"stoneage", "archaeology", "earthclock", "egypt", "mesopotamia", "greek", "roman", "indus", "china",
                "mauryan", "timeline"},
    "computing": {"bits", "computer"},
}
SUBJECT_WORDS = {"computing": r"comput|\bit\b|\bict\b",      # first: "Computer Science" must not fall into plain science
                 "maths": r"math|number|arithmetic|geometry|algebra", "science": r"science|biology|physics|chemistry|nature|environment",
                 "history": r"histor|social|civics|geograph|pakistan studies|islamiyat|culture"}
PALETTE = {"plant": "#3fae5a", "germination": "#7bc043", "moon": "#c9d3ff", "earthsun": "#4da3ff", "watercycle": "#3b9ae1",
           "matter": "#f0aa49", "foodchain": "#6aa84f", "light": "#ffd24a", "magnet": "#e5484d",
           "stoneage": "#c07a3b", "archaeology": "#b8925a", "earthclock": "#7a5bf1", "egypt": "#e3b449", "mesopotamia": "#c9894a",
           "greek": "#7ab8ff", "roman": "#d9534f", "indus": "#d98a4e", "china": "#e5484d", "mauryan": "#f0aa49", "timeline": "#5579ff",
           "shapes3d": "#20b7c4", "counting": "#4da3ff", "numline": "#2b6cb0", "opposites": "#f0aa49", "colours": "#e5484d",
           "lines": "#d9b779", "symmetry": "#ff6b6b", "oddone": "#7a5bf1",
           "bits": "#20b7c4", "solar": "#f0aa49", "cell": "#11a88b", "atom": "#7a5bf1", "circuit": "#315bde",
           "dna": "#d9467a", "geometry": "#20b7c4", "cluster": "#5579ff",
           "animals": "#e8873a", "computer": "#4da3ff"}
VISUAL_KEYS = list(PALETTE)          # what the AI storyboard may choose from (model3d is chosen by topicmatch, never by the AI)
PALETTE["model3d"] = "#e8873a"


def detect_subject(title, text, hint=""):
    """'maths' | 'science' | 'history' | 'computing' | None. The book's subject field wins, else the words of the lesson."""
    h = (hint or "").lower()
    for fam, rx in SUBJECT_WORDS.items():
        if h and re.search(rx, h):
            return fam
    low = f"{title}\n{text}".lower()
    score = {fam: sum(len(re.findall(VISUAL_RULES[k], low)) for k in keys if k in VISUAL_RULES and k != "timeline")
             for fam, keys in FAMILY.items()}
    # dated sentences (535 BC, AD 622) are a strong history signal
    score["history"] += 3 * len(re.findall(r"\b\d{2,4}\s*(?:bc|ad|bce)\b|\b(?:ad|bc)\s*\d{2,4}\b", low))
    best = max(score, key=score.get)
    return best if score[best] >= 4 else None


def extract_events(text, limit=6):
    """Dated facts of a scene -> [{year, label, text}] sorted in time (BC negative, AD positive)."""
    out, seen = [], set()
    for sent in split_sentences(text):
        for m in re.finditer(r"(?:c\.?\s*)?(\d{1,4})\s*(BC|BCE|AD|CE)\b|\b(AD|CE)\s*(\d{1,4})\b", sent):
            n = int(m.group(1) or m.group(4)); era = (m.group(2) or m.group(3)).upper()
            year = -n if era in ("BC", "BCE") else n
            if year in seen or n == 0:
                continue
            seen.add(year)
            out.append({"year": year, "label": f"{n} {'BC' if year < 0 else 'AD'}", "text": trim(sent, 90)})
    return sorted(out, key=lambda e: e["year"])[:limit]


# existing generic scenes a procedural model may replace (anything else keeps its own scene: solar system, cell, atom, circuit ...)
MODEL_REPLACES = {"fish": {"cluster", "animals"}, "ant": {"cluster", "animals"}, "cpu": {"cluster", "computer"}, "heart": {"cluster"},
                  "pendulum": {"cluster"}, "spring_mass": {"cluster"}, "collision_balls": {"cluster"}, "orbit": {"cluster"}, "rc_circuit": {"cluster"},
                  "coordinate_plane": {"cluster", "lines", "geometry", "numline"}}


def _procedural_match(text, title, subject, vtype):
    if not getattr(settings, "EDUPILOT_MODEL_MATCH", True):
        return None
    try:
        m = topicmatch.match_model(text, title, subject)
    except Exception:  # noqa: BLE001 - topic matching must never stop lesson generation
        return None
    if m and vtype in MODEL_REPLACES.get(m["key"], {"cluster"}):
        return m
    return None


def pick_visual(text, kws, index=0, title="", subject=None):
    low, tlow = text.lower(), (title or "").lower()
    allowed = FAMILY.get(subject)
    scores = {}
    for k, rx in VISUAL_RULES.items():
        if (allowed is not None and k not in allowed) or (allowed is None and k == "timeline"):
            continue     # "timeline" is only for books known to be history
        scores[k] = len(re.findall(rx, low)) + 3 * len(re.findall(rx, tlow))
    best = max(scores, key=scores.get) if scores else None
    if best and scores[best] > 0:
        vtype = best
    else:
        vtype = "timeline" if subject == "history" else "cluster"
    model = _procedural_match(text, title, subject, vtype)
    if model:                      # a procedural 3-D model (fish, ant, CPU, heart ...) fits this text better than a generic scene
        key = model["key"]
        visual = {"type": "model3d", "model": key, "sim": procedural.get_model(key).sim,
                  "color": PALETTE["model3d"], "labels": [k.title() for k in kws[:5]], "focus": model["words"], "match_score": model["score"]}
        try:
            top = topicmatch.textrank(text, 1)
            if top:
                visual["summary"] = trim(top[0], 160)
        except Exception:  # noqa: BLE001
            pass
        return visual
    visual = {"type": vtype, "color": PALETTE[vtype], "labels": [k.title() for k in kws[:5]]}
    rx = VISUAL_RULES.get(vtype)
    if rx:   # which parts / words of the topic this scene talks about (the 3-D scene highlights them)
        focus = []
        for m in re.finditer(rx, low):
            w = m.group(0).strip()
            if w and w not in focus:
                focus.append(w)
        visual["focus"] = focus[:12]
    if subject == "history" or vtype in FAMILY["history"]:
        ev = extract_events(text)
        if ev:
            visual["events"] = ev
    return visual


def _group(items, n):
    n = max(1, min(n, len(items)))
    size, extra, out, i = len(items) // n, len(items) % n, [], 0
    for g in range(n):
        step = size + (1 if g < extra else 0)
        out.append(items[i:i + step])
        i += step
    return [g for g in out if g]


def make_quiz(text, max_q=5):
    sents = [s for s in split_sentences(text) if 40 <= len(s) <= 240 and not is_instruction(s)]
    kws = keywords(text, 30)
    if len(kws) < 4:
        return []
    questions, used = [], set()
    for s in sents:
        if len(questions) >= max_q:
            break
        for k in kws:
            if k in used:
                continue
            m = re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", s, re.IGNORECASE)
            if not m:
                continue
            rng = random.Random(len(s) * 31 + len(k))
            pool = [w for w in kws if w != k and not re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", s, re.I)]
            if len(pool) < 3:
                continue
            opts = rng.sample(pool, 3) + [k]
            rng.shuffle(opts)
            used.add(k)
            questions.append({
                "text": "Fill in the blank: " + s[:m.start()] + "_____" + s[m.end():],
                "options": [o.title() for o in opts], "answer_index": opts.index(k),
                "explanation": s,
            })
            break
    return questions


def _scene(stitle, group_sents, kw_fallback, language, subject, vtitle):
    gt = " ".join(group_sents)
    kw = keywords(gt, 6) or kw_fallback[:6]
    ranked = rank_sentences(group_sents, kw)
    points = [trim(x, 130) for x in ranked[:3]]
    visual = pick_visual(gt, kw, 1, vtitle, subject)
    narration = trim(" ".join(group_sents[:4]), 700)
    visual["diagram"] = diagrams.make_spec(stitle, narration, points, visual["labels"], language)
    return {"title": stitle, "narration": narration, "key_points": points, "visual": visual}


def heuristic_plan(title, text, language="en", subject=None):
    max_scenes = getattr(settings, "EDUPILOT_MAX_SCENES", 6)
    all_kw = keywords(text, 12)
    title_full, title = title, short_title(title)
    subject = detect_subject(title, text, subject or "")
    scenes, sect_names = [], []
    sections = split_sections(text)           # teacher's guides: "1. Evolution", "2. Mutation" ... one scene per point
    if sections:
        sections = sections if len(sections) <= max(max_scenes, 8) else [
            (g[0][0], "\n\n".join(b for _, b in g)) for g in _group(sections, max(max_scenes, 8))]
        for head, body in sections:
            sents = [x for x in split_sentences(body) if not is_instruction(x)] or split_sentences(body)
            if not sents:
                continue
            sc = _scene(trim(head.title() if head.isupper() else head[:1].upper() + head[1:], 60), sents, all_kw, language, subject, head)
            sc["visual"] = pick_visual(" ".join(sents), keywords(" ".join(sents), 6), 1, head + " " + title, subject)
            sc["visual"]["diagram"] = diagrams.make_spec(sc["title"], sc["narration"], sc["key_points"], sc["visual"]["labels"], language)
            scenes.append(sc)
            sect_names.append(sc["title"])
    if not scenes:
        sents = split_sentences(text) or [" ".join(text.split())[:300]]
        facts = [x for x in sents if not is_instruction(x)]
        if len(facts) >= 4:     # teaching guides: keep the subject content, drop "Draw X on the chalkboard" lines
            sents = facts
        groups = _group(sents, max(1, round(len(sents) / 3)) if len(sents) > 3 else 1)
        groups = _group(sents, min(len(groups), max_scenes))
        for i, g in enumerate(groups):
            kw = keywords(" ".join(g), 6) or all_kw[:6]
            if i == 0:
                stitle = trim(f"Overview: {title}", 80)
            elif len(kw) >= 2:
                stitle = f"{kw[0].title()} & {kw[1].title()}"
            else:
                stitle = f"{title} – {i + 1}"
            scenes.append(_scene(stitle, g, all_kw, language, subject, stitle if i else title))
    focus_names = sect_names[:3] or [k.title() for k in all_kw[:3]]
    objective = f"Students will be able to explain the main ideas of “{title}”" + (
        f" – including {', '.join(focus_names)}." if focus_names else ".")
    plan = {"title": title_full, "objective": objective, "scenes": scenes, "quiz": make_quiz(text), "generator": "offline", "subject": subject or ""}
    plan["lesson_plan"] = build_lesson_plan(title, text, scenes, all_kw, plan["quiz"], subject=subject)
    return plan


def build_plan(title, text, language="en", subject=None):
    plan = None
    try:
        plan = llm.llm_plan(title, text, language, VISUAL_KEYS, PALETTE)
    except Exception:  # never break lesson creation because the LLM failed
        plan = None
    if plan:
        plan.setdefault("quiz", [])
        if not plan["quiz"]:
            plan["quiz"] = make_quiz(text)
        plan["generator"] = "llm"
        for sc in plan["scenes"]:        # LLM plan without a diagram: derive one so every scene can get a picture
            sc["visual"].setdefault("diagram", diagrams.make_spec(sc["title"], sc["narration"], sc.get("key_points", []),
                                                                  sc["visual"].get("labels", []), language))
        kws = keywords(text, 12)
        extra = plan.pop("extra", {})
        lp = build_lesson_plan(short_title(title), text, plan["scenes"], kws, plan["quiz"], subject=detect_subject(title, text, subject or ""))
        if extra.get("misconceptions"):
            lp["misconceptions"] = extra["misconceptions"]
        if extra.get("vocabulary"):
            lp["vocabulary"] = extra["vocabulary"]
        plan["lesson_plan"] = lp
        return plan
    return heuristic_plan(title, text, language, subject)


# ---------------------------------------------------------------- lesson plan (roadmap s.5 / s.12)
PHASE_SHARE = [("Introduction", 0.12), ("Prediction", 0.13), ("Guided activity", 0.40), ("Discussion", 0.20), ("Short assessment", 0.15)]


def _definition(term, sentences):
    for s in sentences:
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", s, re.IGNORECASE):
            return trim(s, 140)
    return ""


def build_lesson_plan(title, text, scenes, kws, quiz, duration=40, subject=None):
    """Teacher-ready plan: five phases with minutes, vocabulary, probe questions, rubric and the fall-back route.
    Offline and deterministic. It is a DRAFT: a teacher (and for science a subject reviewer) must check it."""
    title = short_title(title)
    sents = [s for s in split_sentences(text) if not is_instruction(s)]
    names = [sc["title"] for sc in scenes]
    kw = [k.title() for k in kws[:6]]
    first, last = (names[0] if names else title), (names[-1] if names else title)
    kw_txt = ", ".join(kw[:3]) if kw else title
    base = {
        "Introduction": f"Show the first 3D scene \"{first}\" and its picture. Ask: what do you already know about {title}? "
                        f"Write 2-3 student ideas on the board and state today's objective.",
        "Prediction": f"Before opening the next scenes, ask students to predict: what will we see about {kw_txt}? "
                      f"Students write or say one prediction and one reason.",
        "Guided activity": f"Walk through all {len(scenes)} scenes in the 3D viewer ({' → '.join(names[:8])}). In each scene let students click the "
                           f"labelled parts, read the narration and compare the 3D model with the picture from the book.",
        "Discussion": f"In pairs, students explain {kw_txt} in their own words and check their earlier prediction. "
                      f"Revisit \"{last}\" and ask: what is the most important idea and what example shows it?",
        "Short assessment": f"Students answer the {len(quiz)}-question quiz and one transfer question: apply {kws[0].title() if kws else title} to a new situation. "
                            f"The teacher reviews the answers before marks are released.",
    }
    topics = ", ".join(names[:4]) or title
    by_subject = {
        "history": {
            "Introduction": f"Open the 3D timeline / scene \"{first}\". Ask: when and where did this happen, and how do we know? Show where {title} fits "
                            f"on the class timeline and state today's objective.",
            "Prediction": f"Before moving on, ask: what problems did people of this time have, and how might they have solved them ({topics})? "
                          f"Students write one prediction with a reason.",
            "Guided activity": f"Tour the scenes ({' → '.join(names[:8])}). In each 3D scene students tap the objects (tools, buildings, people), "
                               f"say who / what / when / why, and add the dated event to their own timeline in the notebook.",
            "Discussion": f"Cause and effect: in groups, choose one change from \"{last}\" and explain what caused it and what it changed. "
                          f"Compare life then and now, and check the earlier predictions.",
            "Short assessment": f"Students answer the {len(quiz)}-question quiz and one source question: look at a picture from the book and write "
                                f"two things it tells us about {title}. The teacher reviews the answers before marks are released.",
        },
        "science": {
            "Introduction": f"Show the 3D scene \"{first}\". Ask: what do you already see or know about {title}? Bring a real object (leaf, torch, "
                            f"ice, magnet ...) where possible and state today's objective.",
            "Prediction": f"Ask students to predict before they touch the model: what will happen with {kw_txt}? Record a prediction and a reason.",
            "Guided activity": f"Observe-and-explain: tour the scenes ({' → '.join(names[:8])}). Students tap each part / button in the 3D model, "
                               f"read what it does, then draw and label it in the notebook.",
            "Discussion": f"In pairs, students explain what they saw using the key words, and compare with their prediction. Revisit \"{last}\": "
                          f"what would change if one part was missing?",
            "Short assessment": f"Students answer the {len(quiz)}-question quiz and one 'what if' question about {kws[0].title() if kws else title}. "
                                f"The teacher reviews the answers before marks are released.",
        },
    }
    acts = by_subject.get(subject, base)
    phases = []
    for name, share in PHASE_SHARE:
        phases.append({"phase": name, "minutes": max(2, round(duration * share)), "activity": acts[name]})
    vocab = [{"term": k.title(), "meaning": _definition(k, sents)} for k in kws[:6] if _definition(k, sents)]
    probes = []
    for i in range(0, min(len(kw) - 1, 6), 2):
        probes.append(f"How is {kw[i]} different from {kw[i + 1]}? Ask students to explain with an example.")
    if kw:
        probes.append(f"A student says \"{kw[0]} is the same in every situation\". When might that not be true? (Check against the book.)")
    rubric = (f"4 Achieved: explains {kw_txt} correctly in own words with an example.\n"
              f"3 Secure: explains most ideas; one small gap or missing example.\n"
              f"2 Developing: names the terms but cannot explain how they connect.\n"
              f"1 Beginning: needs support; revisit the scenes and the picture notes, then reassess.")
    return {
        "phases": phases, "duration": duration, "vocabulary": vocab, "misconceptions": [], "misconception_probes": probes[:4],
        "rubric": rubric, "success_criteria": f"I can explain {kw_txt} in my own words and answer the quiz questions.",
        "assessment_objectives": f"Recall and explain the main ideas of {title}; apply one idea to a new example.",
        "fallback": "No headset or 3D needed: read each scene's narration on any screen or printout, label the scene picture in the notebook, "
                    "discuss in pairs, then answer the quiz. Every learner works towards the same objective.",
        "draft_note": "Auto-generated draft. A teacher must check it against the book before publishing (probe questions are prompts, not verified misconceptions).",
    }
