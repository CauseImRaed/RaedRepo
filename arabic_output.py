"""
MindMate Analysis Engine - Arabic Output & Report Formatting
All user-facing text constants and report generators.
"""

from models import DailyAnalysis, FifteenDayAnalysis, ThirtyDayAnalysis, MoodLevel

# ──────────────────────────────────────────────────────────────────────────────
# Mood labels
# ──────────────────────────────────────────────────────────────────────────────

MOOD_LABELS_AR = {
    1: "سيء جداً 😢",
    2: "سيء 😔",
    3: "محايد 😐",
    4: "جيد 🙂",
    5: "جيد جداً 😄",
}

MOOD_LABELS_SHORT = {
    1: "سيء جداً",
    2: "سيء",
    3: "محايد",
    4: "جيد",
    5: "جيد جداً",
}

# ──────────────────────────────────────────────────────────────────────────────
# Output formatting
# ──────────────────────────────────────────────────────────────────────────────

SEPARATOR = "═" * 55
SEPARATOR_THIN = "─" * 55
HEADER_CHAR = "▸"


def print_header(text: str):
    print(f"\n{SEPARATOR}")
    print(f"  {HEADER_CHAR} {text}")
    print(SEPARATOR)


def print_subheader(text: str):
    print(f"\n  {SEPARATOR_THIN}")
    print(f"  {text}")
    print(f"  {SEPARATOR_THIN}")


def format_score(score: float | None, label: str = "") -> str:
    if score is None:
        return f"  {label}: غير متوفر"
    return f"  {label}: {score:.0f}%"


def format_bar(score: float, width: int = 20) -> str:
    """Create visual progress bar."""
    if score is None:
        return "[" + "·" * width + "]"
    filled = int((score / 100) * width)
    return "[" + "█" * filled + "·" * (width - filled) + f"] {score:.0f}%"


# ──────────────────────────────────────────────────────────────────────────────
# Daily Report
# ──────────────────────────────────────────────────────────────────────────────

def format_daily_report(analysis: DailyAnalysis) -> str:
    lines = []
    lines.append(f"\n{SEPARATOR}")
    lines.append(f"  📊 التقرير اليومي — {analysis.analysis_date}")
    lines.append(SEPARATOR)

    # Mood
    if analysis.mood_score is not None:
        lines.append(f"  المزاج: {format_bar(analysis.mood_score)}")
        lines.append(f"  عدد إدخالات المزاج: {analysis.mood_entry_count}")
    else:
        lines.append("  المزاج: لم يتم تسجيل مزاج اليوم")

    # Questionnaire scores
    lines.append(f"\n  {SEPARATOR_THIN}")
    lines.append("  مؤشرات الاستبيانات:")
    if analysis.anxiety_score is not None:
        lines.append(f"    القلق:    {format_bar(analysis.anxiety_score)}")
    if analysis.depression_score is not None:
        lines.append(f"    الاكتئاب: {format_bar(analysis.depression_score)}")
    if analysis.stress_score is not None:
        lines.append(f"    الإجهاد:  {format_bar(analysis.stress_score)}")
    if all(s is None for s in [analysis.anxiety_score, analysis.depression_score, analysis.stress_score]):
        lines.append("    لا توجد بيانات استبيانات لهذا اليوم")

    # Combined
    lines.append(f"\n  {SEPARATOR_THIN}")
    if analysis.wellbeing_score is not None:
        lines.append(f"  نتيجة اليوم: {analysis.wellbeing_score:.0f}%")
        lines.append(f"  التصنيف: {analysis.risk_label_ar}")
    else:
        lines.append("  نتيجة اليوم: غير متوفرة (بيانات غير كافية)")

    lines.append(SEPARATOR)
    return "\n".join(lines)


def print_daily_report(analysis: DailyAnalysis):
    print(format_daily_report(analysis))


# ──────────────────────────────────────────────────────────────────────────────
# 15-Day Report
# ──────────────────────────────────────────────────────────────────────────────

def format_fifteen_day_report(analysis: FifteenDayAnalysis) -> str:
    lines = []
    lines.append(f"\n{'═' * 60}")
    lines.append(f"  📋 تقرير تحليل 15 يوم")
    lines.append(f"  الفترة: {analysis.start_date} إلى {analysis.end_date}")
    lines.append("═" * 60)

    lines.append(f"\n  المؤشر العام خلال 15 يوم: {analysis.risk_label_ar}")
    lines.append(f"  متوسط الحالة النفسية: {analysis.average_wellbeing:.0f}%")
    lines.append(f"  الاتجاه: {analysis.trend_ar}")
    lines.append(f"  الاستقرار: {analysis.stability_ar}")

    # Domain averages
    lines.append(f"\n  {SEPARATOR_THIN}")
    lines.append("  متوسط المؤشرات:")
    if analysis.anxiety_avg is not None:
        lines.append(f"    القلق:    {format_bar(analysis.anxiety_avg)}")
    if analysis.depression_avg is not None:
        lines.append(f"    الاكتئاب: {format_bar(analysis.depression_avg)}")
    if analysis.stress_avg is not None:
        lines.append(f"    الإجهاد:  {format_bar(analysis.stress_avg)}")

    # Score graph
    if analysis.daily_scores:
        lines.append(f"\n  {SEPARATOR_THIN}")
        lines.append("  مخطط النتائج اليومية:")
        for i, score in enumerate(analysis.daily_scores):
            bar_len = int(score / 5)
            day_label = f"يوم {i+1:2d}"
            lines.append(f"    {day_label} │{'▓' * bar_len}{'░' * (20 - bar_len)}│ {score:.0f}%")

    # Recommendations
    if analysis.recommendations_ar:
        lines.append(f"\n  {SEPARATOR_THIN}")
        lines.append("  💡 التوصيات:")
        for rec in analysis.recommendations_ar:
            lines.append(f"    • {rec}")

    # Adaptive adjustments
    if analysis.adaptive_adjustments_ar:
        lines.append(f"\n  {SEPARATOR_THIN}")
        lines.append("  ⚙️ تعديلات النظام التكيفي:")
        for adj in analysis.adaptive_adjustments_ar:
            lines.append(f"    • {adj}")

    lines.append("")
    lines.append("═" * 60)
    lines.append("  ⚠️ تنبيه: هذا تحليل أولي لأغراض تعليمية فقط.")
    lines.append("  لا يُعد بديلاً عن التقييم السريري المتخصص.")
    lines.append("═" * 60)
    return "\n".join(lines)


def print_fifteen_day_report(analysis: FifteenDayAnalysis):
    print(format_fifteen_day_report(analysis))


# ──────────────────────────────────────────────────────────────────────────────
# 30-Day Report (Comprehensive)
# ──────────────────────────────────────────────────────────────────────────────

def format_thirty_day_report(analysis: ThirtyDayAnalysis) -> str:
    lines = []
    num_days = len(analysis.daily_scores)
    W = 65  # report width
    sep_thick = "═" * W
    sep_thin = "─" * (W - 4)

    lines.append(f"\n{sep_thick}")
    lines.append(f"  📋 تقرير التحليل الشامل — {num_days} يوم")
    lines.append(f"  الفترة: {analysis.start_date} إلى {analysis.end_date}")
    lines.append(sep_thick)

    # ── 1. Overall Summary ──
    lines.append(f"\n  {sep_thin}")
    lines.append("  ▸ ملخص الحالة العامة")
    lines.append(f"  {sep_thin}")
    lines.append(f"  التصنيف العام: {analysis.risk_label_ar}")
    lines.append(f"  متوسط الحالة النفسية: {format_bar(analysis.average_wellbeing)}")
    lines.append(f"  مسار الخطورة: {analysis.severity_trajectory_ar}")
    lines.append(f"  الاتجاه: {analysis.overall_trend_ar}")
    lines.append(f"  ثبات الاتجاه: {analysis.trend_consistency_ar}")
    lines.append(f"  الاستقرار: {analysis.stability_ar}")
    lines.append(f"  أفضل يوم: {analysis.best_day_score:.0f}%  |  أسوأ يوم: {analysis.worst_day_score:.0f}%  |  المدى: {analysis.score_range:.0f}%")

    # ── 2. Cross-Period Comparison ──
    if analysis.first_half_wellbeing > 0 or analysis.second_half_wellbeing > 0:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ مقارنة الفترتين (النصف الأول مقابل الثاني)")
        lines.append(f"  {sep_thin}")
        lines.append(f"  النصف الأول:  {format_bar(analysis.first_half_wellbeing)}")
        lines.append(f"  النصف الثاني: {format_bar(analysis.second_half_wellbeing)}")
        lines.append(f"  المقارنة: {analysis.period_comparison_ar}")
        if analysis.improvement_percentage != 0:
            sign = "+" if analysis.improvement_percentage > 0 else ""
            lines.append(f"  نسبة التغيير: {sign}{analysis.improvement_percentage:.1f}%")

    # ── 3. Domain Deep Dive ──
    lines.append(f"\n  {sep_thin}")
    lines.append("  ▸ تحليل المجالات")
    lines.append(f"  {sep_thin}")
    if analysis.anxiety_avg is not None:
        lines.append(f"  القلق:    {format_bar(analysis.anxiety_avg)}  {analysis.anxiety_trend_ar}")
    if analysis.depression_avg is not None:
        lines.append(f"  الاكتئاب: {format_bar(analysis.depression_avg)}  {analysis.depression_trend_ar}")
    if analysis.stress_avg is not None:
        lines.append(f"  الإجهاد:  {format_bar(analysis.stress_avg)}  {analysis.stress_trend_ar}")
    if analysis.dominant_concern_ar:
        lines.append(f"\n  المجال المهيمن: {analysis.dominant_concern_ar}")

    # ── 4. Weekly Patterns ──
    if analysis.weekly_pattern_detected:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ النمط الأسبوعي")
        lines.append(f"  {sep_thin}")
        lines.append(f"  📅 {analysis.weekly_pattern_ar}")

    # ── 5. Domain Correlations ──
    if analysis.domain_correlation_ar:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ ترابط المجالات")
        lines.append(f"  {sep_thin}")
        for corr in analysis.domain_correlation_ar:
            lines.append(f"    {corr}")

    # ── 6. Score History Chart ──
    if analysis.daily_scores:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ مخطط النتائج اليومية")
        lines.append(f"  {sep_thin}")
        for i, score in enumerate(analysis.daily_scores):
            bar_len = int(score / 5)
            day_label = f"يوم {i+1:2d}"
            filled = "▓" * bar_len
            empty = "░" * (20 - bar_len)
            # Color code based on risk level
            if score >= 75:
                indicator = "✅"
            elif score >= 50:
                indicator = "⚠️"
            elif score >= 25:
                indicator = "🟠"
            else:
                indicator = "🔴"
            lines.append(f"    {day_label} │{filled}{empty}│ {score:.0f}% {indicator}")

    # ── 7. Recommendations ──
    if analysis.recommendations_ar:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ 💡 التوصيات الشاملة")
        lines.append(f"  {sep_thin}")
        for i, rec in enumerate(analysis.recommendations_ar, 1):
            lines.append(f"  {i}. {rec}")

    # ── 8. Adaptive Adjustments ──
    if analysis.adaptive_adjustments_ar:
        lines.append(f"\n  {sep_thin}")
        lines.append("  ▸ ⚙️ تعديلات النظام التكيفي")
        lines.append(f"  {sep_thin}")
        for adj in analysis.adaptive_adjustments_ar:
            lines.append(f"    • {adj}")

    # ── Footer ──
    lines.append("")
    lines.append(sep_thick)
    lines.append("  ⚠️ تنبيه: هذا تحليل شامل لأغراض تعليمية فقط.")
    lines.append("  لا يُعد بديلاً عن التقييم السريري المتخصص.")
    lines.append(sep_thick)
    return "\n".join(lines)


def print_thirty_day_report(analysis: ThirtyDayAnalysis):
    print(format_thirty_day_report(analysis))


# ──────────────────────────────────────────────────────────────────────────────
# Welcome & Menu
# ──────────────────────────────────────────────────────────────────────────────

WELCOME_TEXT = """
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║     🧠  محرك تحليل MindMate — النسخة التجريبية            ║
║                                                           ║
║     تحليل أولي للصحة النفسية لأغراض تعليمية وبحثية       ║
║     هذا النظام ليس أداة تشخيص سريري                      ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
"""

MAIN_MENU = """
  ┌─────────────────────────────────────┐
  │         القائمة الرئيسية            │
  ├─────────────────────────────────────┤
  │  1. تسجيل المزاج                   │
  │  2. الإجابة على أسئلة الاستبيان     │
  │  3. عرض تقرير اليوم                │
  │  4. عرض تقرير 15 يوم               │
  │  5. عرض تقرير 30 يوم (شامل)        │
  │  6. عرض توزيع الأسئلة التكيفي       │
  │  7. تشغيل السيناريو التجريبي       │
  │  8. مسح البيانات والبدء من جديد     │
  │  0. خروج                           │
  └─────────────────────────────────────┘
"""

DEMO_MENU = """
  ┌─────────────────────────────────────┐
  │       السيناريوهات التجريبية        │
  ├─────────────────────────────────────┤
  │  ── سيناريو 15 يوم ──              │
  │  1. مستخدم مستقر (صحي)             │
  │  2. مستخدم قلق                     │
  │  3. مستخدم مكتئب                   │
  │  4. مستخدم مجهد                    │
  │                                     │
  │  ── سيناريو 30 يوم (شامل) ──       │
  │  5. مستخدم مستقر (صحي)             │
  │  6. مستخدم قلق                     │
  │  7. مستخدم مكتئب                   │
  │  8. مستخدم مجهد                    │
  │                                     │
  │  0. رجوع                           │
  └─────────────────────────────────────┘
"""
