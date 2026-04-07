"""
MindMate Analysis Engine - Adaptive Questionnaire Selection
Selects which questions to deliver based on observed signals.
"""

import random
from models import AdaptiveState, QuestionnaireResponse, DailyAnalysis
from questionnaires import get_all_questions, QuestionItem

# Minimum weight for any questionnaire domain (prevents complete removal)
MIN_WEIGHT = 0.15
# Boost factor when a domain score is elevated
BOOST_FACTOR = 0.10
# Threshold for considering a domain score "elevated" (0-100 normalized)
ELEVATION_THRESHOLD = 45
# Number of recent days to consider for adaptive logic
LOOKBACK_DAYS = 5
# Minimum days between question deliveries
QUESTION_INTERVAL_DAYS = 2
# Number of questions to deliver per session
MIN_QUESTIONS_PER_SESSION = 1
MAX_QUESTIONS_PER_SESSION = 3


def update_adaptive_weights(
    state: AdaptiveState,
    recent_analyses: list[DailyAnalysis],
) -> AdaptiveState:
    """
    Update questionnaire distribution weights based on recent score trends.

    Logic:
    - Look at the last LOOKBACK_DAYS daily analyses
    - If anxiety scores are consistently elevated, boost GAD-7 weight
    - If depression scores are consistently elevated, boost PHQ-9 weight
    - If stress scores are consistently elevated, boost PSS-10 weight
    - Never let any domain drop below MIN_WEIGHT
    """
    # Start with base equal distribution
    gad7_w = 0.333
    phq9_w = 0.333
    pss10_w = 0.334

    if not recent_analyses:
        state.gad7_weight = gad7_w
        state.phq9_weight = phq9_w
        state.pss10_weight = pss10_w
        return state

    # Get the last N analyses
    sorted_analyses = sorted(recent_analyses, key=lambda a: a.analysis_date)
    window = sorted_analyses[-LOOKBACK_DAYS:]

    # Count elevated days per domain
    anx_elevated_days = 0
    dep_elevated_days = 0
    str_elevated_days = 0
    anx_total = 0
    dep_total = 0
    str_total = 0

    for analysis in window:
        if analysis.anxiety_score is not None:
            anx_total += 1
            if analysis.anxiety_score > ELEVATION_THRESHOLD:
                anx_elevated_days += 1
        if analysis.depression_score is not None:
            dep_total += 1
            if analysis.depression_score > ELEVATION_THRESHOLD:
                dep_elevated_days += 1
        if analysis.stress_score is not None:
            str_total += 1
            if analysis.stress_score > ELEVATION_THRESHOLD:
                str_elevated_days += 1

    # Calculate elevation ratios (what fraction of measured days are elevated)
    anx_ratio = anx_elevated_days / max(anx_total, 1)
    dep_ratio = dep_elevated_days / max(dep_total, 1)
    str_ratio = str_elevated_days / max(str_total, 1)

    # Apply boosts proportional to elevation ratio
    gad7_w += BOOST_FACTOR * anx_ratio
    phq9_w += BOOST_FACTOR * dep_ratio
    pss10_w += BOOST_FACTOR * str_ratio

    # Normalize to sum to 1.0
    total = gad7_w + phq9_w + pss10_w
    gad7_w /= total
    phq9_w /= total
    pss10_w /= total

    # Enforce minimum weight per domain
    weights = [gad7_w, phq9_w, pss10_w]
    for i in range(len(weights)):
        if weights[i] < MIN_WEIGHT:
            deficit = MIN_WEIGHT - weights[i]
            weights[i] = MIN_WEIGHT
            # Redistribute deficit from the other weights proportionally
            others_total = sum(weights[j] for j in range(len(weights)) if j != i)
            if others_total > 0:
                for j in range(len(weights)):
                    if j != i:
                        weights[j] -= deficit * (weights[j] / others_total)

    # Final normalize
    total = sum(weights)
    state.gad7_weight = round(weights[0] / total, 3)
    state.phq9_weight = round(weights[1] / total, 3)
    state.pss10_weight = round(weights[2] / total, 3)

    return state


def should_deliver_questions(
    state: AdaptiveState,
    current_date: str,
    day_number: int,
) -> bool:
    """
    Determine if questions should be delivered today.
    Questions are delivered every QUESTION_INTERVAL_DAYS.
    """
    if not state.last_question_day:
        return True

    # Simple logic: deliver on even days (0-indexed) or if enough days have passed
    if day_number % QUESTION_INTERVAL_DAYS == 0:
        return True

    return False


def select_questions(
    state: AdaptiveState,
    all_responses: list[QuestionnaireResponse],
    num_questions: int | None = None,
) -> list[QuestionItem]:
    """
    Select questions to deliver based on adaptive weights.

    Strategy:
    1. Determine how many questions to deliver (1-3).
    2. Use weights to decide the domain distribution.
    3. Prefer questions not yet asked in the current cycle.
    4. If all questions in a domain have been asked, allow re-asking.
    """
    all_questions = get_all_questions()

    if num_questions is None:
        # Randomly choose 1-3 questions
        num_questions = random.randint(MIN_QUESTIONS_PER_SESSION, MAX_QUESTIONS_PER_SESSION)

    # Determine domain allocation based on weights
    domain_allocation = _allocate_domains(
        num_questions,
        state.gad7_weight,
        state.phq9_weight,
        state.pss10_weight,
    )

    # Build set of already-asked question IDs
    asked_ids = set(state.asked_question_ids)

    selected = []
    for domain, count in domain_allocation.items():
        domain_questions = all_questions.get(domain, [])
        # Prefer unanswered questions
        unanswered = [q for q in domain_questions if q.question_id not in asked_ids]
        if not unanswered:
            # Reset: all questions asked, start fresh for this domain
            unanswered = domain_questions.copy()

        # Select up to 'count' questions
        chosen = random.sample(unanswered, min(count, len(unanswered)))
        selected.extend(chosen)

    return selected


def _allocate_domains(
    total: int,
    gad7_w: float,
    phq9_w: float,
    pss10_w: float,
) -> dict[str, int]:
    """
    Distribute 'total' question slots across domains based on weights.
    Ensures at least 1 slot goes to the highest-weighted domain
    and uses probabilistic allocation for the rest.
    """
    if total <= 0:
        return {}

    domains = [
        ("GAD7", gad7_w),
        ("PHQ9", phq9_w),
        ("PSS10", pss10_w),
    ]

    allocation = {"GAD7": 0, "PHQ9": 0, "PSS10": 0}

    for _ in range(total):
        # Weighted random selection
        r = random.random()
        cumulative = 0
        for domain, weight in domains:
            cumulative += weight
            if r <= cumulative:
                allocation[domain] += 1
                break

    # Ensure at least one domain gets a question
    if all(v == 0 for v in allocation.values()):
        # Shouldn't happen, but fallback
        top_domain = max(domains, key=lambda d: d[1])[0]
        allocation[top_domain] = 1

    return allocation


def mark_questions_asked(state: AdaptiveState, question_ids: list[str]) -> AdaptiveState:
    """Record that the given questions have been asked."""
    state.asked_question_ids.extend(question_ids)
    return state


def get_weight_description_ar(state: AdaptiveState) -> str:
    """Get an Arabic description of current weights."""
    return (
        f"  القلق (GAD-7): {state.gad7_weight * 100:.0f}%\n"
        f"  الاكتئاب (PHQ-9): {state.phq9_weight * 100:.0f}%\n"
        f"  الإجهاد (PSS-10): {state.pss10_weight * 100:.0f}%"
    )
