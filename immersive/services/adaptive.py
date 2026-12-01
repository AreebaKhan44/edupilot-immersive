"""Adaptive learning: what the student knows, how hard a question is, and when to revise.

Pure functions first (easy to test), Django glue at the bottom.

  * Bayesian Knowledge Tracing (BKT) - P(student knows the topic) after every answer.
  * Elo / Rasch (1-parameter IRT) - student ability and question difficulty on the same scale.
  * SM-2 (classic) and FSRS (stability / difficulty / retrievability) - when to show a question again.
    FSRS uses the published FSRS-4.5 default weights (not trained on this school's data) - good starting values, not personalised.

Evidence = the automatic check of a quiz answer (right / wrong). It is a signal for teaching decisions, NOT the marks:
the teacher's marks stay the official result (see analytics / outcomes).
"""
import math
from datetime import timedelta

from django.utils import timezone

# ====================================================================== BKT
BKT_DEFAULT = {"p_init": 0.20, "p_learn": 0.15, "p_guess": 0.25, "p_slip": 0.10}


def bkt_update(p_known, correct, p_learn=BKT_DEFAULT["p_learn"], p_guess=BKT_DEFAULT["p_guess"], p_slip=BKT_DEFAULT["p_slip"]):
    """Posterior P(known) given one answer, then the chance the student learned something from the attempt."""
    if correct:
        num = p_known * (1 - p_slip)
        den = num + (1 - p_known) * p_guess
    else:
        num = p_known * p_slip
        den = num + (1 - p_known) * (1 - p_guess)
    post = num / den if den > 0 else p_known
    return min(0.999, max(0.001, post + (1 - post) * p_learn))


def bkt_label(p):
    return "Mastered" if p >= 0.85 else "Getting there" if p >= 0.6 else "Needs practice" if p >= 0.35 else "Not yet learned"


# ====================================================================== Elo / Rasch
def p_correct(student, item):
    """Rasch / 1PL: chance the student answers the item right (ratings on the 400-point Elo scale)."""
    return 1.0 / (1.0 + 10 ** ((item - student) / 400.0))


def elo_update(student, item, correct, n_student=0, n_item=0):
    """Returns (new_student, new_item). K shrinks as evidence grows (fast at first, steady later)."""
    exp = p_correct(student, item)
    s = 1.0 if correct else 0.0
    ks = max(12.0, 40.0 / (1 + n_student / 12.0))
    ki = max(8.0, 30.0 / (1 + n_item / 15.0))
    return student + ks * (s - exp), item - ki * (s - exp)


# ====================================================================== SM-2
def sm2_update(ease, interval, reps, quality):
    """quality 0-5. Returns (ease, interval_days, reps)."""
    if quality < 3:
        return max(1.3, ease), 1, 0
    ease = max(1.3, ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    reps += 1
    interval = 1 if reps == 1 else 6 if reps == 2 else max(1, int(round(interval * ease)))
    return ease, interval, reps


# ====================================================================== FSRS (4.5 defaults)
FSRS_W = [0.4872, 1.4003, 3.7145, 13.8206, 5.1618, 1.2298, 0.8975, 0.031, 1.6474, 0.1367, 1.0461, 2.1072, 0.0793, 0.3246, 1.587, 0.2272, 2.8755]
FACTOR, DECAY = 19.0 / 81.0, -0.5
AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4


def _clamp_d(d):
    return min(10.0, max(1.0, d))


def fsrs_retrievability(elapsed_days, stability):
    return (1 + FACTOR * elapsed_days / max(stability, 1e-6)) ** DECAY if stability > 0 else 0.0


def fsrs_interval(stability, retention=0.9):
    """Days until the chance of remembering drops to `retention`."""
    return max(1, int(round(stability / FACTOR * (retention ** (1 / DECAY) - 1))))


def fsrs_next(stability, difficulty, elapsed_days, grade, w=FSRS_W):
    """One review. stability == 0 means a brand-new card. Returns (stability, difficulty)."""
    if stability <= 0:                                    # first time this question is seen
        return max(w[grade - 1], 0.1), _clamp_d(w[4] - w[5] * (grade - 3))
    r = fsrs_retrievability(elapsed_days, stability)
    d = difficulty - w[6] * (grade - 3)
    d = _clamp_d(w[7] * (w[4] - w[5] * (4 - 3)) + (1 - w[7]) * d)         # pull back toward the "easy" start value
    if grade == AGAIN:
        s = w[11] * d ** (-w[12]) * ((stability + 1) ** w[13] - 1) * math.exp(w[14] * (1 - r))
        s = min(s, stability)
    else:
        hard = w[15] if grade == HARD else 1.0
        easy = w[16] if grade == EASY else 1.0
        s = stability * (1 + math.exp(w[8]) * (11 - d) * stability ** (-w[9]) * (math.exp(w[10] * (1 - r)) - 1) * hard * easy)
    return max(s, 0.1), d


# ====================================================================== Django glue
def _models():
    from .. import models as m
    return m


def record_attempt(user, lesson, questions, answers):
    """Called after a quiz is submitted: updates mastery (BKT), ability/difficulty (Elo) and the review schedule (FSRS) for every question.
    `answers` = {str(question.pk): chosen index}. Never raises into the quiz view."""
    try:
        m = _models()
        sk, _ = m.SkillMastery.objects.get_or_create(user=user, lesson=lesson)
        sr, _ = m.StudentRating.objects.get_or_create(user=user)
        for q in questions:
            if str(q.pk) not in answers:
                continue
            ok = int(answers[str(q.pk)]) == q.answer_index
            _apply(sk, sr, q, ok, user)
        sk.save(); sr.save()
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception("adaptive update failed (quiz result is not affected)")


def record_practice(user, question, correct):
    """One revision answer (Revise page): same updates, one question at a time."""
    m = _models()
    sk, _ = m.SkillMastery.objects.get_or_create(user=user, lesson=question.lesson)
    sr, _ = m.StudentRating.objects.get_or_create(user=user)
    _apply(sk, sr, question, correct, user)
    sk.save(); sr.save()


def _apply(sk, sr, q, ok, user):
    m = _models()
    sk.p_known = bkt_update(sk.p_known, ok)
    sk.attempts += 1
    sk.correct += int(ok)
    item, _ = m.ItemRating.objects.get_or_create(question=q)
    sr.rating, item.rating = elo_update(sr.rating, item.rating, ok, sr.n, item.n)
    sr.n += 1; item.n += 1
    item.save()
    now = timezone.now()
    card, created = m.ReviewCard.objects.get_or_create(user=user, question=q, defaults={"due": now})
    elapsed = ((now - card.last_review).total_seconds() / 86400.0) if card.last_review else 0.0
    card.stability, card.difficulty = fsrs_next(card.stability, card.difficulty, elapsed, GOOD if ok else AGAIN)
    card.ease, card.interval_days, card.reps = sm2_update(card.ease, card.interval_days, card.reps, 4 if ok else 1)
    if not ok:
        card.lapses += 1
    card.last_review = now
    card.due = now + timedelta(days=fsrs_interval(card.stability) if ok else 0, minutes=10 if not ok else 0)
    card.save()


def mastery_rows(user):
    """[{lesson, p_known, percent, label, attempts, correct}] weakest first - for the student and teacher pages."""
    m = _models()
    rows = []
    for s in m.SkillMastery.objects.filter(user=user).select_related("lesson").order_by("p_known"):
        rows.append({"lesson": s.lesson, "p_known": s.p_known, "percent": round(s.p_known * 100), "label": bkt_label(s.p_known),
                     "attempts": s.attempts, "correct": s.correct})
    return rows


def due_cards(user, limit=10):
    m = _models()
    return list(m.ReviewCard.objects.filter(user=user, due__lte=timezone.now()).select_related("question", "question__lesson").order_by("due")[:limit])


def pick_questions(user, lesson_ids=None, n=5):
    """Practice set: questions that are due first, then new ones whose difficulty is closest to the student's ability
    (the most informative ones, where the chance of a right answer is near 50-75%)."""
    m = _models()
    sr = m.StudentRating.objects.filter(user=user).first()
    ability = sr.rating if sr else 1000.0
    chosen = [c.question for c in due_cards(user, n)]
    if len(chosen) < n:
        qs = m.Question.objects.exclude(pk__in=[q.pk for q in chosen])
        if lesson_ids is not None:
            qs = qs.filter(lesson_id__in=lesson_ids)
        seen = set(m.ReviewCard.objects.filter(user=user).values_list("question_id", flat=True))
        ratings = {r.question_id: r.rating for r in m.ItemRating.objects.filter(question__in=qs)}
        cand = [q for q in qs.select_related("lesson")[:400] if q.pk not in seen]
        target = ability - 100                                  # a little easier than ability: ~64 % chance of success
        cand.sort(key=lambda q: abs(ratings.get(q.pk, 1000.0) - target))
        chosen += cand[: n - len(chosen)]
    if len(chosen) < n:                                          # nothing new left: practise early what comes up soonest
        early = m.ReviewCard.objects.filter(user=user).exclude(question__in=chosen).select_related("question", "question__lesson").order_by("due")
        if lesson_ids is not None:
            early = early.filter(question__lesson_id__in=lesson_ids)
        chosen += [c.question for c in early[: n - len(chosen)]]
    return chosen
