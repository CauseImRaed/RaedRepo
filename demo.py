"""
MindMate Analysis Engine - Demo Scenarios
Pre-built scenarios for testing the engine with different user profiles.
"""

import random
import uuid
from datetime import date, timedelta

from models import (
    UserProfile, MoodEntry, QuestionnaireResponse,
    AdaptiveState
)
from questionnaires import get_all_questions
from scoring import compute_daily_analysis
from adaptive import update_adaptive_weights, select_questions, mark_questions_asked
from storage import Storage
from arabic_output import (
    print_header, print_daily_report, print_fifteen_day_report,
    print_thirty_day_report,
    SEPARATOR_THIN
)


# ──────────────────────────────────────────────────────────────────────────────
# Scenario Profiles
# ──────────────────────────────────────────────────────────────────────────────

SCENARIOS = {
    "stable": {
        "name_ar": "مستخدم مستقر (صحي)",
        "description_ar": "شخص ذو حالة نفسية مستقرة وجيدة مع تقلبات طفيفة طبيعية",
        "mood_range": (3, 5),       # mostly good moods
        "mood_bias": 4,             # tends toward good
        "gad7_range": (0, 1),       # minimal anxiety
        "phq9_range": (0, 1),       # minimal depression
        "pss10_range": (0, 1),      # low stress
    },
    "anxious": {
        "name_ar": "مستخدم قلق",
        "description_ar": "شخص يعاني من مستويات قلق مرتفعة بشكل مستمر",
        "mood_range": (2, 4),
        "mood_bias": 3,
        "gad7_range": (2, 3),       # high anxiety scores
        "phq9_range": (0, 2),       # some depression
        "pss10_range": (1, 2),      # moderate stress
    },
    "depressed": {
        "name_ar": "مستخدم مكتئب",
        "description_ar": "شخص يعاني من أعراض اكتئاب ملحوظة",
        "mood_range": (1, 3),
        "mood_bias": 2,
        "gad7_range": (0, 2),
        "phq9_range": (2, 3),       # high depression scores
        "pss10_range": (1, 2),
    },
    "stressed": {
        "name_ar": "مستخدم مجهد",
        "description_ar": "شخص يعاني من مستويات إجهاد مرتفعة",
        "mood_range": (2, 4),
        "mood_bias": 3,
        "gad7_range": (1, 2),
        "phq9_range": (0, 2),
        "pss10_range": (2, 4),      # high stress scores
    },
}


def _gen_id() -> str:
    return str(uuid.uuid4())[:8]


def _biased_mood(low: int, high: int, bias: int) -> int:
    """Generate mood value biased toward a certain level."""
    values = list(range(low, high + 1))
    weights = [1] * len(values)
    for i, v in enumerate(values):
        if v == bias:
            weights[i] = 3
        elif abs(v - bias) == 1:
            weights[i] = 2
    return random.choices(values, weights=weights, k=1)[0]


def run_demo_scenario(
    scenario_key: str,
    storage: Storage,
    num_days: int = 17,
    seed: int | None = 42,
) -> str:
    """
    Run a complete demo scenario over num_days.
    Returns the user_id of the simulated user.

    Progressive report triggers:
    - At day 15: first 15-day analysis + initial 30-day analysis
    - At days 20, 25: updated 30-day analysis
    - At day 30+: full comprehensive 30-day analysis
    """
    if seed is not None:
        random.seed(seed)

    scenario = SCENARIOS[scenario_key]
    user_id = f"demo_{scenario_key}"
    all_questions = get_all_questions()

    # Clear previous demo data for this user
    storage.clear_user_data(user_id)

    # Create user
    user = UserProfile(user_id=user_id, name=scenario["name_ar"])
    storage.save_user(user)

    # Initialize adaptive state
    adaptive_state = AdaptiveState(user_id=user_id)

    print_header(f"🧪 تشغيل السيناريو: {scenario['name_ar']}")
    print(f"  {scenario['description_ar']}")
    print(f"  عدد الأيام: {num_days}")

    start_date = date.today() - timedelta(days=num_days - 1)
    daily_analyses = []

    # Report trigger milestones
    report_milestones = {15, 20, 25, 30}

    for day_num in range(num_days):
        current_date = start_date + timedelta(days=day_num)
        date_str = current_date.isoformat()
        actual_day = day_num + 1  # 1-indexed

        # ── Generate mood entries (1-3 per day) ──
        num_moods = random.randint(1, 3)
        mood_entries = []
        for _ in range(num_moods):
            mood_val = _biased_mood(
                scenario["mood_range"][0],
                scenario["mood_range"][1],
                scenario["mood_bias"],
            )
            entry = MoodEntry(
                entry_id=_gen_id(),
                user_id=user_id,
                entry_date=date_str,
                mood_value=mood_val,
                mood_label=f"mood_{mood_val}",
                note=None,
            )
            storage.save_mood_entry(entry)
            mood_entries.append(entry)

        # ── Questionnaire (every 2 days) ──
        day_responses = []
        if day_num % 2 == 0:
            # Update adaptive weights
            adaptive_state = update_adaptive_weights(adaptive_state, daily_analyses)

            # Select questions
            questions = select_questions(adaptive_state, [], num_questions=2)
            adaptive_state = mark_questions_asked(
                adaptive_state,
                [q.question_id for q in questions]
            )
            adaptive_state.last_question_day = date_str

            for q in questions:
                # Simulate answer based on scenario profile
                q_type = q.questionnaire_type
                if q_type == "GAD7":
                    low, high = scenario["gad7_range"]
                elif q_type == "PHQ9":
                    low, high = scenario["phq9_range"]
                else:  # PSS10
                    low, high = scenario["pss10_range"]

                answer_idx = random.randint(low, min(high, len(q.option_scores) - 1))
                answer_val = q.option_scores[answer_idx]

                resp = QuestionnaireResponse(
                    response_id=_gen_id(),
                    user_id=user_id,
                    question_id=q.question_id,
                    questionnaire_type=q_type,
                    question_index=q.question_index,
                    answer_index=answer_idx,
                    answer_value=answer_val,
                    response_date=date_str,
                )
                storage.save_questionnaire_response(resp)
                day_responses.append(resp)

        # ── Compute daily analysis ──
        all_responses = storage.load_questionnaire_responses(user_id, date_str)

        analysis = compute_daily_analysis(
            user_id=user_id,
            analysis_date=date_str,
            mood_entries=mood_entries,
            questionnaire_responses=all_responses,
        )
        storage.save_daily_analysis(analysis)
        daily_analyses.append(analysis)

        # Print brief daily summary
        score_str = f"{analysis.wellbeing_score:.0f}%" if analysis.wellbeing_score else "—"
        mood_str = f"{analysis.mood_score:.0f}%" if analysis.mood_score else "—"
        q_count = len(day_responses)
        print(f"  يوم {actual_day:2d} ({date_str}): "
              f"المزاج={mood_str}  النتيجة={score_str}  "
              f"أسئلة={q_count}  التصنيف: {analysis.risk_label_ar or '—'}")

        # ── Progressive report triggers ──
        if actual_day in report_milestones:
            from scoring import compute_fifteen_day_analysis, compute_thirty_day_analysis

            if actual_day == 15:
                # First milestone: show 15-day analysis
                print(f"\n  {'=' * 50}")
                print(f"  📊 تقرير المرحلة: اليوم {actual_day}")
                print(f"  {'=' * 50}")
                fifteen_day = compute_fifteen_day_analysis(user_id, daily_analyses)
                if fifteen_day:
                    storage.save_fifteen_day_analysis(fifteen_day)
                    print_fifteen_day_report(fifteen_day)

            # Show 30-day analysis at every milestone (15, 20, 25, 30)
            thirty_day = compute_thirty_day_analysis(user_id, daily_analyses)
            if thirty_day:
                storage.save_thirty_day_analysis(thirty_day)
                n = len(thirty_day.daily_scores)
                if n < 30:
                    next_m = None
                    for m in [20, 25, 30]:
                        if n < m:
                            next_m = m
                            break
                    if next_m:
                        print(f"\n  ℹ️ تحليل أولي ({n} يوم). التحديث القادم عند {next_m} يوم.")
                print_thirty_day_report(thirty_day)

    # Save final adaptive state
    storage.save_adaptive_state(adaptive_state)

    # ── Print final daily report ──
    if daily_analyses:
        print_daily_report(daily_analyses[-1])

    # ── Final reports (if not already printed at a milestone) ──
    final_day = num_days
    if final_day not in report_milestones:
        from scoring import compute_fifteen_day_analysis, compute_thirty_day_analysis

        # 15-day analysis
        if final_day >= 15:
            fifteen_day = compute_fifteen_day_analysis(user_id, daily_analyses)
            if fifteen_day:
                storage.save_fifteen_day_analysis(fifteen_day)
                print_fifteen_day_report(fifteen_day)

        # 30-day analysis
        thirty_day = compute_thirty_day_analysis(user_id, daily_analyses)
        if thirty_day:
            storage.save_thirty_day_analysis(thirty_day)
            print_thirty_day_report(thirty_day)
        elif final_day < 15:
            print("\n  ⚠️ لا توجد بيانات كافية للتحليل الشامل")

    return user_id
