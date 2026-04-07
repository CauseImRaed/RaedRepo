"""
MindMate Analysis Engine - CLI Interface
Interactive command-line interface for manual testing.
"""

import uuid
from datetime import date

from models import (
    UserProfile, MoodEntry, QuestionnaireResponse, AdaptiveState
)
from questionnaires import get_all_questions, get_question_by_id
from scoring import compute_daily_analysis, compute_fifteen_day_analysis, compute_thirty_day_analysis
from adaptive import (
    update_adaptive_weights, select_questions, mark_questions_asked,
    should_deliver_questions, get_weight_description_ar
)
from storage import Storage
from arabic_output import (
    WELCOME_TEXT, MAIN_MENU, DEMO_MENU,
    MOOD_LABELS_AR, MOOD_LABELS_SHORT,
    print_header, print_subheader, print_daily_report, print_fifteen_day_report,
    print_thirty_day_report,
    SEPARATOR, SEPARATOR_THIN,
)
from demo import run_demo_scenario, SCENARIOS


DEFAULT_USER_ID = "user_1"


def _gen_id() -> str:
    return str(uuid.uuid4())[:8]


def _get_or_create_user(storage: Storage) -> UserProfile:
    """Get existing user or create default one."""
    user = storage.load_user(DEFAULT_USER_ID)
    if not user:
        user = UserProfile(user_id=DEFAULT_USER_ID, name="مستخدم")
        storage.save_user(user)
    return user


def _get_or_create_adaptive_state(storage: Storage, user_id: str) -> AdaptiveState:
    """Get existing adaptive state or create new one."""
    state = storage.load_adaptive_state(user_id)
    if not state:
        state = AdaptiveState(user_id=user_id)
    return state


def _input_ar(prompt: str) -> str:
    """Get input with Arabic prompt."""
    try:
        return input(f"  {prompt}").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


# ──────────────────────────────────────────────────────────────────────────────
# Mood Entry
# ──────────────────────────────────────────────────────────────────────────────

def handle_mood_entry(storage: Storage, user_id: str):
    """Handle mood entry from user."""
    print_header("📝 تسجيل المزاج")
    today = date.today().isoformat()
    print(f"  التاريخ: {today}")

    while True:
        print("\n  كيف تشعر الآن؟")
        print("  1 = سيء جداً 😢")
        print("  2 = سيء 😔")
        print("  3 = محايد 😐")
        print("  4 = جيد 🙂")
        print("  5 = جيد جداً 😄")

        choice = _input_ar("اختر رقم (1-5): ")
        if choice not in ("1", "2", "3", "4", "5"):
            print("  ❌ اختيار غير صحيح. الرجاء اختيار رقم من 1 إلى 5.")
            continue

        mood_val = int(choice)
        mood_label = MOOD_LABELS_SHORT.get(mood_val, "")

        note = _input_ar("ملاحظة قصيرة (اختياري، اضغط Enter للتخطي): ")
        if not note:
            note = None

        entry = MoodEntry(
            entry_id=_gen_id(),
            user_id=user_id,
            entry_date=today,
            mood_value=mood_val,
            mood_label=mood_label,
            note=note,
        )
        storage.save_mood_entry(entry)
        print(f"\n  ✅ تم تسجيل المزاج: {MOOD_LABELS_AR[mood_val]}")

        again = _input_ar("هل تريد تسجيل مزاج آخر؟ (ن/لا): ")
        if again not in ("ن", "نعم", "y", "yes"):
            break

    # Show today's mood entries
    entries = storage.load_mood_entries(user_id, today)
    print(f"\n  إدخالات المزاج اليوم: {len(entries)}")
    for e in entries:
        label = MOOD_LABELS_AR.get(e.mood_value, "?")
        note_str = f" — {e.note}" if e.note else ""
        print(f"    • {label}{note_str}")


# ──────────────────────────────────────────────────────────────────────────────
# Questionnaire
# ──────────────────────────────────────────────────────────────────────────────

def handle_questionnaire(storage: Storage, user_id: str):
    """Handle questionnaire delivery and response collection."""
    print_header("📋 أسئلة الاستبيان")
    today = date.today().isoformat()

    # Load adaptive state
    state = _get_or_create_adaptive_state(storage, user_id)

    # Update weights based on recent analyses
    analyses = storage.load_daily_analyses(user_id)
    state = update_adaptive_weights(state, analyses)

    # Select questions
    questions = select_questions(state, [], num_questions=None)

    if not questions:
        print("  لا توجد أسئلة متاحة حالياً.")
        return

    print(f"  لديك {len(questions)} سؤال/أسئلة اليوم:\n")

    for i, q in enumerate(questions):
        print(f"  ┌── سؤال {i+1}/{len(questions)} ({q.questionnaire_type}) ──")
        print(f"  │ {q.text_ar}")
        print("  │")
        for j, opt in enumerate(q.options_ar):
            print(f"  │  {j}. {opt}")
        print("  └" + "─" * 40)

        while True:
            choice = _input_ar(f"اختر رقم (0-{len(q.options_ar)-1}): ")
            try:
                idx = int(choice)
                if 0 <= idx < len(q.options_ar):
                    break
            except ValueError:
                pass
            print(f"  ❌ اختيار غير صحيح. الرجاء اختيار رقم من 0 إلى {len(q.options_ar)-1}.")

        answer_val = q.option_scores[idx]
        resp = QuestionnaireResponse(
            response_id=_gen_id(),
            user_id=user_id,
            question_id=q.question_id,
            questionnaire_type=q.questionnaire_type,
            question_index=q.question_index,
            answer_index=idx,
            answer_value=answer_val,
            response_date=today,
        )
        storage.save_questionnaire_response(resp)
        print(f"  ✅ تم تسجيل الإجابة: {q.options_ar[idx]}\n")

    # Update adaptive state
    state = mark_questions_asked(state, [q.question_id for q in questions])
    state.last_question_day = today
    storage.save_adaptive_state(state)

    print("  ✅ تم الانتهاء من أسئلة اليوم. شكراً لك!")


# ──────────────────────────────────────────────────────────────────────────────
# Reports
# ──────────────────────────────────────────────────────────────────────────────

def handle_daily_report(storage: Storage, user_id: str):
    """Generate and display today's report."""
    today = date.today().isoformat()

    mood_entries = storage.load_mood_entries(user_id, today)
    q_responses = storage.load_questionnaire_responses(user_id, today)

    analysis = compute_daily_analysis(user_id, today, mood_entries, q_responses)
    storage.save_daily_analysis(analysis)
    print_daily_report(analysis)


def handle_fifteen_day_report(storage: Storage, user_id: str):
    """Generate and display 15-day analysis."""
    analyses = storage.load_daily_analyses(user_id)

    if len(analyses) < 3:
        print("\n  ⚠️ لا توجد بيانات كافية.")
        print(f"  الأيام المسجلة: {len(analyses)}. يلزم 3 أيام على الأقل.")
        return

    fifteen = compute_fifteen_day_analysis(user_id, analyses)
    if fifteen:
        storage.save_fifteen_day_analysis(fifteen)
        print_fifteen_day_report(fifteen)
    else:
        print("\n  ⚠️ لم يتم العثور على بيانات كافية لإنشاء تقرير 15 يوم.")


def handle_thirty_day_report(storage: Storage, user_id: str):
    """إنشاء وعرض تقرير 30 يوم الشامل.

    Trigger rules:
    - Before 15 days: no report
    - At 15+ days: initial report appears
    - After 15 days: report updates every 5 days (20, 25, 30)
    - At 30+ days: full comprehensive analysis
    """
    analyses = storage.load_daily_analyses(user_id)
    valid = [a for a in analyses if a.wellbeing_score is not None]

    if len(valid) < 15:
        print("\n  ⚠️ لا توجد بيانات كافية للتحليل الشامل.")
        print(f"  الأيام المسجلة: {len(valid)}. يلزم 15 يوماً على الأقل.")
        remaining = 15 - len(valid)
        print(f"  باقي {remaining} يوم للتحليل الأولي.")
        return

    thirty = compute_thirty_day_analysis(user_id, analyses)
    if thirty:
        storage.save_thirty_day_analysis(thirty)
        num_days = len(thirty.daily_scores)
        if num_days < 30:
            next_milestone = None
            for m in [20, 25, 30]:
                if num_days < m:
                    next_milestone = m
                    break
            if next_milestone:
                print(f"\n  ℹ️ هذا تحليل أولي بناءً على {num_days} يوم. "
                      f"التحديث القادم عند {next_milestone} يوم.")
        print_thirty_day_report(thirty)
    else:
        print("\n  ⚠️ لم يتم العثور على بيانات كافية لإنشاء تقرير 30 يوم.")


# ──────────────────────────────────────────────────────────────────────────────
# Adaptive Weights Display
# ──────────────────────────────────────────────────────────────────────────────

def handle_show_weights(storage: Storage, user_id: str):
    """Show current adaptive questionnaire distribution."""
    print_header("⚙️ توزيع الأسئلة التكيفي")

    state = _get_or_create_adaptive_state(storage, user_id)
    analyses = storage.load_daily_analyses(user_id)
    state = update_adaptive_weights(state, analyses)

    print(f"\n  التوزيع الحالي للأسئلة:")
    print(get_weight_description_ar(state))
    print(f"\n  عدد الأسئلة التي تم طرحها: {len(state.asked_question_ids)}")
    print(f"  آخر يوم لطرح أسئلة: {state.last_question_day or 'لم يتم بعد'}")


# ──────────────────────────────────────────────────────────────────────────────
# Demo Handler
# ──────────────────────────────────────────────────────────────────────────────

def handle_demo(storage: Storage):
    """Run a demo scenario."""
    print(DEMO_MENU)
    choice = _input_ar("اختر رقم السيناريو: ")

    # 15-day demos (17 days of data)
    scenario_map_15 = {"1": "stable", "2": "anxious", "3": "depressed", "4": "stressed"}
    # 30-day demos (32 days of data)
    scenario_map_30 = {"5": "stable", "6": "anxious", "7": "depressed", "8": "stressed"}

    if choice == "0":
        return
    if choice in scenario_map_15:
        scenario_key = scenario_map_15[choice]
        run_demo_scenario(scenario_key, storage, num_days=17)
    elif choice in scenario_map_30:
        scenario_key = scenario_map_30[choice]
        run_demo_scenario(scenario_key, storage, num_days=32)
    else:
        print("  ❌ اختيار غير صحيح.")


# ──────────────────────────────────────────────────────────────────────────────
# Clear Data
# ──────────────────────────────────────────────────────────────────────────────

def handle_clear(storage: Storage):
    """Clear all data."""
    confirm = _input_ar("⚠️ هل أنت متأكد من مسح جميع البيانات؟ (نعم/لا): ")
    if confirm in ("نعم", "ن", "y", "yes"):
        storage.clear_all_data()
        print("  ✅ تم مسح جميع البيانات.")
    else:
        print("  تم إلغاء العملية.")


# ──────────────────────────────────────────────────────────────────────────────
# Main Loop
# ──────────────────────────────────────────────────────────────────────────────

def run_cli():
    """Main CLI entry point."""
    storage = Storage()
    print(WELCOME_TEXT)

    user = _get_or_create_user(storage)
    user_id = user.user_id

    while True:
        print(MAIN_MENU)
        choice = _input_ar("اختر رقم: ")

        if choice == "1":
            handle_mood_entry(storage, user_id)
        elif choice == "2":
            handle_questionnaire(storage, user_id)
        elif choice == "3":
            handle_daily_report(storage, user_id)
        elif choice == "4":
            handle_fifteen_day_report(storage, user_id)
        elif choice == "5":
            handle_thirty_day_report(storage, user_id)
        elif choice == "6":
            handle_show_weights(storage, user_id)
        elif choice == "7":
            handle_demo(storage)
        elif choice == "8":
            handle_clear(storage)
        elif choice == "0":
            print("\n  👋 مع السلامة! نتمنى لك يوماً سعيداً.")
            break
        else:
            print("  ❌ اختيار غير صحيح. الرجاء المحاولة مرة أخرى.")
