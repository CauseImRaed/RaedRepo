"""
MindMate Analysis Engine - Scoring Logic
Computes daily scores, 15-day analyses, risk classification, and trends.
"""

import statistics
from models import (
    MoodEntry, QuestionnaireResponse, DailyAnalysis,
    FifteenDayAnalysis, ThirtyDayAnalysis, RiskLevel
)
from questionnaires import QUESTIONNAIRE_INFO


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Weights for combining mood and questionnaire data
MOOD_WEIGHT = 0.40
QUESTIONNAIRE_WEIGHT = 0.60  # Split among available questionnaire domains

# Risk level thresholds (wellbeing score, higher = better)
RISK_THRESHOLDS = [
    (75, 100, RiskLevel.HEALTHY, "صحي / مستقر"),
    (50, 74,  RiskLevel.MILD,    "خطر خفيف"),
    (25, 49,  RiskLevel.MODERATE, "خطر متوسط"),
    (0,  24,  RiskLevel.HIGH,    "خطر مرتفع"),
]

# Trend labels
TREND_LABELS = {
    "improving": "تحسن ↑",
    "declining": "تراجع ↓",
    "stable": "مستقر ↔",
}

STABILITY_LABELS = {
    "stable": "مستقر",
    "variable": "متذبذب",
    "highly_variable": "متذبذب بشدة",
}


# ---------------------------------------------------------------------------
# Mood Scoring
# ---------------------------------------------------------------------------

def compute_mood_score(entries: list[MoodEntry]) -> float | None:
    """
    Compute daily mood score from all mood entries.
    Maps 1-5 scale to 0-100 (higher = better).
    Uses the average of all entries for the day.
    """
    if not entries:
        return None
    values = [e.mood_value for e in entries]
    avg = statistics.mean(values)
    # Map 1-5 to 0-100
    score = ((avg - 1) / 4) * 100
    return round(score, 1)


# ---------------------------------------------------------------------------
# Questionnaire Scoring
# ---------------------------------------------------------------------------

def compute_questionnaire_raw_score(
    responses: list[QuestionnaireResponse],
    q_type: str
) -> float | None:
    """
    Compute the raw score for a questionnaire type from responses.
    Only computes if we have at least 1 response.
    Prorates the score based on how many items we have vs total items.
    """
    type_responses = [r for r in responses if r.questionnaire_type == q_type]
    if not type_responses:
        return None

    info = QUESTIONNAIRE_INFO[q_type]
    total_items = info["item_count"]

    # Sum actual answer values
    actual_sum = sum(r.answer_value for r in type_responses)
    answered_count = len(type_responses)

    # Prorate: estimate full-scale score based on answered items
    if answered_count < total_items:
        prorated_score = (actual_sum / answered_count) * total_items
    else:
        prorated_score = actual_sum

    return round(prorated_score, 2)


def normalize_questionnaire_score(raw_score: float, q_type: str) -> float:
    """
    Normalize a questionnaire raw score to 0-100 scale.
    Higher value = more symptoms/worse mental health.
    """
    max_score = QUESTIONNAIRE_INFO[q_type]["max_score"]
    normalized = (raw_score / max_score) * 100
    return round(min(100, max(0, normalized)), 1)


def classify_questionnaire_severity(raw_score: float, q_type: str) -> tuple[str, str]:
    """
    Classify a questionnaire score into severity levels.
    Returns (arabic_label, english_key).
    """
    info = QUESTIONNAIRE_INFO[q_type]
    for low, high, label_ar, key in info["severity_thresholds"]:
        if low <= raw_score <= high:
            return label_ar, key
    # Default fallback
    last = info["severity_thresholds"][-1]
    return last[2], last[3]


# ---------------------------------------------------------------------------
# Combined Wellbeing Score
# ---------------------------------------------------------------------------

def compute_wellbeing_score(
    mood_score: float | None,
    anxiety_normalized: float | None,
    depression_normalized: float | None,
    stress_normalized: float | None,
) -> float | None:
    """
    Compute combined wellbeing score (0-100, higher = better).

    Mood contributes 40%, questionnaire data contributes 60%.
    Questionnaire scores are inverted (100 - symptom_score) so that
    higher = better for the combined score.

    If no questionnaire data, mood gets 100% weight.
    If no mood data, questionnaires get 100% weight.
    """
    components = []
    weights = []

    # Mood component (already higher = better)
    if mood_score is not None:
        components.append(mood_score)
        weights.append(MOOD_WEIGHT)

    # Questionnaire components (invert: higher symptoms → lower wellbeing)
    q_scores = []
    if anxiety_normalized is not None:
        q_scores.append(100 - anxiety_normalized)
    if depression_normalized is not None:
        q_scores.append(100 - depression_normalized)
    if stress_normalized is not None:
        q_scores.append(100 - stress_normalized)

    if q_scores:
        q_avg = statistics.mean(q_scores)
        components.append(q_avg)
        weights.append(QUESTIONNAIRE_WEIGHT)

    if not components:
        return None

    # Normalize weights to sum to 1
    total_w = sum(weights)
    weighted_sum = sum(c * w for c, w in zip(components, weights))
    score = weighted_sum / total_w

    return round(score, 1)


def classify_risk_level(wellbeing_score: float) -> tuple[RiskLevel, str]:
    """Classify wellbeing score into a risk level."""
    for low, high, level, label_ar in RISK_THRESHOLDS:
        if low <= wellbeing_score <= high:
            return level, label_ar
    return RiskLevel.HIGH, "خطر مرتفع"


# ---------------------------------------------------------------------------
# Daily Analysis
# ---------------------------------------------------------------------------

def compute_daily_analysis(
    user_id: str,
    analysis_date: str,
    mood_entries: list[MoodEntry],
    questionnaire_responses: list[QuestionnaireResponse],
) -> DailyAnalysis:
    """
    Compute the full daily analysis from mood entries and questionnaire responses.
    """
    # Mood
    mood_score = compute_mood_score(mood_entries)

    # Questionnaire scores
    anxiety_raw = compute_questionnaire_raw_score(questionnaire_responses, "GAD7")
    depression_raw = compute_questionnaire_raw_score(questionnaire_responses, "PHQ9")
    stress_raw = compute_questionnaire_raw_score(questionnaire_responses, "PSS10")

    anxiety_norm = normalize_questionnaire_score(anxiety_raw, "GAD7") if anxiety_raw is not None else None
    depression_norm = normalize_questionnaire_score(depression_raw, "PHQ9") if depression_raw is not None else None
    stress_norm = normalize_questionnaire_score(stress_raw, "PSS10") if stress_raw is not None else None

    # Combined
    wellbeing = compute_wellbeing_score(mood_score, anxiety_norm, depression_norm, stress_norm)

    # Risk classification
    risk_level = RiskLevel.HEALTHY
    risk_label = ""
    if wellbeing is not None:
        risk_level, risk_label = classify_risk_level(wellbeing)

    return DailyAnalysis(
        analysis_date=analysis_date,
        user_id=user_id,
        mood_score=mood_score,
        mood_entry_count=len(mood_entries),
        anxiety_score=anxiety_norm,
        depression_score=depression_norm,
        stress_score=stress_norm,
        wellbeing_score=wellbeing,
        risk_level=risk_level.value,
        risk_label_ar=risk_label,
    )


# ---------------------------------------------------------------------------
# 15-Day Analysis
# ---------------------------------------------------------------------------

def compute_fifteen_day_analysis(
    user_id: str,
    daily_analyses: list[DailyAnalysis],
) -> FifteenDayAnalysis | None:
    """
    Compute a 15-day summary from daily analyses.
    Requires at least 3 days of data.
    """
    # Filter out days without wellbeing scores
    valid = [d for d in daily_analyses if d.wellbeing_score is not None]
    if len(valid) < 3:
        return None

    # Sort by date
    valid.sort(key=lambda d: d.analysis_date)

    # Take last 15 days
    window = valid[-15:]
    scores = [d.wellbeing_score for d in window]

    # Average wellbeing
    avg_wellbeing = round(statistics.mean(scores), 1)

    # Trend: compare first half average to second half average
    mid = len(scores) // 2
    first_half = statistics.mean(scores[:mid]) if mid > 0 else avg_wellbeing
    second_half = statistics.mean(scores[mid:]) if mid < len(scores) else avg_wellbeing
    diff = second_half - first_half

    if diff > 5:
        trend = "improving"
    elif diff < -5:
        trend = "declining"
    else:
        trend = "stable"

    # Stability (coefficient of variation)
    if len(scores) > 1:
        stdev = statistics.stdev(scores)
        cv = (stdev / avg_wellbeing * 100) if avg_wellbeing > 0 else 0
        if cv < 10:
            stability = "stable"
        elif cv < 25:
            stability = "variable"
        else:
            stability = "highly_variable"
    else:
        stability = "stable"

    # Risk classification
    risk_level, risk_label = classify_risk_level(avg_wellbeing)

    # Domain averages
    anx_scores = [d.anxiety_score for d in window if d.anxiety_score is not None]
    dep_scores = [d.depression_score for d in window if d.depression_score is not None]
    str_scores = [d.stress_score for d in window if d.stress_score is not None]

    anxiety_avg = round(statistics.mean(anx_scores), 1) if anx_scores else None
    depression_avg = round(statistics.mean(dep_scores), 1) if dep_scores else None
    stress_avg = round(statistics.mean(str_scores), 1) if str_scores else None

    # Recommendations
    recommendations = _generate_recommendations(
        avg_wellbeing, anxiety_avg, depression_avg, stress_avg, trend, stability
    )

    # Adaptive adjustments description
    adjustments = _describe_adaptive_adjustments(anxiety_avg, depression_avg, stress_avg)

    return FifteenDayAnalysis(
        user_id=user_id,
        start_date=window[0].analysis_date,
        end_date=window[-1].analysis_date,
        average_wellbeing=avg_wellbeing,
        trend=trend,
        trend_ar=TREND_LABELS.get(trend, trend),
        stability=stability,
        stability_ar=STABILITY_LABELS.get(stability, stability),
        risk_level=risk_level.value,
        risk_label_ar=risk_label,
        anxiety_avg=anxiety_avg,
        depression_avg=depression_avg,
        stress_avg=stress_avg,
        daily_scores=scores,
        recommendations_ar=recommendations,
        adaptive_adjustments_ar=adjustments,
    )


def _generate_recommendations(
    avg_wellbeing: float,
    anxiety_avg: float | None,
    depression_avg: float | None,
    stress_avg: float | None,
    trend: str,
    stability: str,
) -> list[str]:
    """Generate Arabic recommendations based on analysis."""
    recs = []

    if avg_wellbeing >= 75:
        recs.append("حالتك النفسية جيدة بشكل عام. استمر في الحفاظ على نمط حياتك الحالي.")
    elif avg_wellbeing >= 50:
        recs.append("هناك بعض المؤشرات التي تستحق الانتباه. ننصح بمراقبة حالتك النفسية.")
    elif avg_wellbeing >= 25:
        recs.append("⚠️ المؤشرات تشير إلى وجود ضغط نفسي متوسط. يُنصح بالتحدث مع متخصص.")
    else:
        recs.append("🔴 المؤشرات تشير إلى ضغط نفسي مرتفع. يُنصح بشدة بطلب المساعدة المتخصصة.")

    if anxiety_avg is not None and anxiety_avg > 50:
        recs.append("📊 مستوى القلق مرتفع. قد تساعدك تمارين التنفس والاسترخاء.")

    if depression_avg is not None and depression_avg > 50:
        recs.append("📊 مستوى مؤشرات الاكتئاب مرتفع. التواصل الاجتماعي والنشاط البدني قد يساعدان.")

    if stress_avg is not None and stress_avg > 50:
        recs.append("📊 مستوى الإجهاد مرتفع. حاول تنظيم وقتك وتقليل المهام غير الضرورية.")

    if trend == "declining":
        recs.append("📉 هناك اتجاه تنازلي في حالتك النفسية. يُرجى الانتباه.")
    elif trend == "improving":
        recs.append("📈 هناك تحسن ملحوظ في حالتك النفسية. استمر!")

    if stability == "highly_variable":
        recs.append("📊 مزاجك متذبذب بشكل ملحوظ. الروتين اليومي المنتظم قد يساعد في الاستقرار.")

    return recs


def _describe_adaptive_adjustments(
    anxiety_avg: float | None,
    depression_avg: float | None,
    stress_avg: float | None,
) -> list[str]:
    """Describe what adaptive adjustments were made to questionnaire distribution."""
    adjustments = []
    threshold = 50  # Above this = elevated

    if anxiety_avg is not None and anxiety_avg > threshold:
        adjustments.append("تمت زيادة أسئلة القلق (GAD-7) في الأيام القادمة نظراً لارتفاع مؤشرات القلق.")
    if depression_avg is not None and depression_avg > threshold:
        adjustments.append("تمت زيادة أسئلة الاكتئاب (PHQ-9) في الأيام القادمة نظراً لارتفاع مؤشرات الاكتئاب.")
    if stress_avg is not None and stress_avg > threshold:
        adjustments.append("تمت زيادة أسئلة الإجهاد (PSS-10) في الأيام القادمة نظراً لارتفاع مؤشرات الإجهاد.")

    if not adjustments:
        adjustments.append("التوزيع الحالي للأسئلة متوازن بين جميع المقاييس.")

    return adjustments


# ---------------------------------------------------------------------------
# 30-Day Comprehensive Analysis
# ---------------------------------------------------------------------------

# Trend labels for 30-day (reusing existing + new)
PERIOD_COMPARISON_LABELS = {
    "improved": "تحسّن ملحوظ ↑",
    "declined": "تراجع ملحوظ ↓",
    "stable": "مستقر ↔",
}

TREND_CONSISTENCY_LABELS = {
    "consistent": "اتجاه ثابت",
    "fluctuating": "متذبذب",
    "reversal": "انعكاس في الاتجاه",
}

SEVERITY_TRAJECTORY_LABELS = {
    "escalating": "🔴 تصاعد في الخطورة",
    "de-escalating": "🟢 تناقص في الخطورة",
    "chronic": "🟠 مستمر ومزمن",
    "recovering": "💚 في مرحلة تعافٍ",
    "healthy": "✅ صحي ومستقر",
}

DOMAIN_NAMES_AR = {
    "anxiety": "القلق",
    "depression": "الاكتئاب",
    "stress": "الإجهاد",
}


def compute_thirty_day_analysis(
    user_id: str,
    daily_analyses: list[DailyAnalysis],
) -> ThirtyDayAnalysis | None:
    """
    Compute a comprehensive 30-day analysis from daily analyses.

    Trigger rules:
    - Before 15 days: returns None
    - At 15+ days: produces analysis (progressively richer at 20, 25, 30 days)
    - At 30+ days: all features unlock (cross-period, weekly patterns, etc.)
    """
    # Filter valid data
    valid = [d for d in daily_analyses if d.wellbeing_score is not None]
    if len(valid) < 15:
        return None

    # Sort by date
    valid.sort(key=lambda d: d.analysis_date)

    # Take last 30 days
    window = valid[-30:]
    scores = [d.wellbeing_score for d in window]
    num_days = len(scores)

    # --- Overall Scores ---
    avg_wellbeing = round(statistics.mean(scores), 1)
    risk_level, risk_label = classify_risk_level(avg_wellbeing)

    # --- Stability Metrics ---
    worst_day = round(min(scores), 1)
    best_day = round(max(scores), 1)
    score_range = round(best_day - worst_day, 1)

    if len(scores) > 1:
        stdev = statistics.stdev(scores)
        cv = (stdev / avg_wellbeing * 100) if avg_wellbeing > 0 else 0
        if cv < 10:
            stability = "stable"
        elif cv < 25:
            stability = "variable"
        else:
            stability = "highly_variable"
    else:
        stability = "stable"

    # --- Cross-Period Comparison ---
    first_half_wellbeing = 0.0
    second_half_wellbeing = 0.0
    period_comparison = "stable"
    improvement_pct = 0.0

    if num_days >= 20:
        mid = num_days // 2
        first_half_scores = scores[:mid]
        second_half_scores = scores[mid:]
        first_half_wellbeing = round(statistics.mean(first_half_scores), 1)
        second_half_wellbeing = round(statistics.mean(second_half_scores), 1)

        if first_half_wellbeing > 0:
            improvement_pct = round(
                ((second_half_wellbeing - first_half_wellbeing) / first_half_wellbeing) * 100, 1
            )
        diff = second_half_wellbeing - first_half_wellbeing
        if diff > 5:
            period_comparison = "improved"
        elif diff < -5:
            period_comparison = "declined"
        else:
            period_comparison = "stable"

    # --- Overall Trend ---
    mid = len(scores) // 2
    first_half_avg = statistics.mean(scores[:mid]) if mid > 0 else avg_wellbeing
    second_half_avg = statistics.mean(scores[mid:]) if mid < len(scores) else avg_wellbeing
    trend_diff = second_half_avg - first_half_avg

    if trend_diff > 5:
        overall_trend = "improving"
    elif trend_diff < -5:
        overall_trend = "declining"
    else:
        overall_trend = "stable"

    # --- Trend Consistency ---
    trend_consistency = _compute_trend_consistency(scores)

    # --- Domain Averages & Trends ---
    anx_scores = [d.anxiety_score for d in window if d.anxiety_score is not None]
    dep_scores = [d.depression_score for d in window if d.depression_score is not None]
    str_scores = [d.stress_score for d in window if d.stress_score is not None]

    anxiety_avg = round(statistics.mean(anx_scores), 1) if anx_scores else None
    depression_avg = round(statistics.mean(dep_scores), 1) if dep_scores else None
    stress_avg = round(statistics.mean(str_scores), 1) if str_scores else None

    anxiety_trend = _compute_domain_trend(anx_scores) if len(anx_scores) >= 4 else "stable"
    depression_trend = _compute_domain_trend(dep_scores) if len(dep_scores) >= 4 else "stable"
    stress_trend = _compute_domain_trend(str_scores) if len(str_scores) >= 4 else "stable"

    # --- Dominant Concern ---
    dominant_concern, dominant_concern_ar = _identify_dominant_concern(
        anxiety_avg, depression_avg, stress_avg
    )

    # --- Weekly Pattern Detection (needs 14+ days) ---
    weekly_detected = False
    weekly_pattern_ar = ""
    if num_days >= 14:
        weekly_detected, weekly_pattern_ar = _detect_weekly_pattern(window)

    # --- Domain Correlation (needs 10+ data points) ---
    domain_correlation_ar = []
    if num_days >= 10:
        domain_correlation_ar = _compute_domain_correlations(window)

    # --- Severity Trajectory ---
    severity_trajectory = _classify_severity_trajectory(
        scores, avg_wellbeing, overall_trend, period_comparison
    )

    # --- Comprehensive Recommendations ---
    recommendations = _generate_thirty_day_recommendations(
        avg_wellbeing=avg_wellbeing,
        anxiety_avg=anxiety_avg,
        depression_avg=depression_avg,
        stress_avg=stress_avg,
        overall_trend=overall_trend,
        trend_consistency=trend_consistency,
        stability=stability,
        severity_trajectory=severity_trajectory,
        period_comparison=period_comparison,
        dominant_concern=dominant_concern,
        weekly_detected=weekly_detected,
        num_days=num_days,
    )

    # --- Adaptive Adjustments ---
    adjustments = _describe_adaptive_adjustments(anxiety_avg, depression_avg, stress_avg)

    return ThirtyDayAnalysis(
        user_id=user_id,
        start_date=window[0].analysis_date,
        end_date=window[-1].analysis_date,
        average_wellbeing=avg_wellbeing,
        risk_level=risk_level.value,
        risk_label_ar=risk_label,
        first_half_wellbeing=first_half_wellbeing,
        second_half_wellbeing=second_half_wellbeing,
        period_comparison=period_comparison,
        period_comparison_ar=PERIOD_COMPARISON_LABELS.get(period_comparison, period_comparison),
        improvement_percentage=improvement_pct,
        overall_trend=overall_trend,
        overall_trend_ar=TREND_LABELS.get(overall_trend, overall_trend),
        trend_consistency=trend_consistency,
        trend_consistency_ar=TREND_CONSISTENCY_LABELS.get(trend_consistency, trend_consistency),
        stability=stability,
        stability_ar=STABILITY_LABELS.get(stability, stability),
        worst_day_score=worst_day,
        best_day_score=best_day,
        score_range=score_range,
        anxiety_avg=anxiety_avg,
        depression_avg=depression_avg,
        stress_avg=stress_avg,
        anxiety_trend=anxiety_trend,
        depression_trend=depression_trend,
        stress_trend=stress_trend,
        anxiety_trend_ar=TREND_LABELS.get(anxiety_trend, anxiety_trend),
        depression_trend_ar=TREND_LABELS.get(depression_trend, depression_trend),
        stress_trend_ar=TREND_LABELS.get(stress_trend, stress_trend),
        dominant_concern=dominant_concern,
        dominant_concern_ar=dominant_concern_ar,
        weekly_pattern_detected=weekly_detected,
        weekly_pattern_ar=weekly_pattern_ar,
        domain_correlation_ar=domain_correlation_ar,
        daily_scores=scores,
        recommendations_ar=recommendations,
        adaptive_adjustments_ar=adjustments,
        severity_trajectory=severity_trajectory,
        severity_trajectory_ar=SEVERITY_TRAJECTORY_LABELS.get(severity_trajectory, severity_trajectory),
    )


# ---------------------------------------------------------------------------
# 30-Day Helper Functions
# ---------------------------------------------------------------------------

def _compute_trend_consistency(scores: list[float]) -> str:
    """
    Determine if the trend is consistent, fluctuating, or shows a reversal.
    Splits scores into thirds and compares the direction of change between each pair.
    """
    if len(scores) < 6:
        return "consistent"

    third = len(scores) // 3
    seg1 = statistics.mean(scores[:third])
    seg2 = statistics.mean(scores[third:2 * third])
    seg3 = statistics.mean(scores[2 * third:])

    dir1 = seg2 - seg1  # first → second
    dir2 = seg3 - seg2  # second → third

    # Check if directions agree
    if (dir1 > 3 and dir2 > 3) or (dir1 < -3 and dir2 < -3):
        return "consistent"
    elif (dir1 > 3 and dir2 < -3) or (dir1 < -3 and dir2 > 3):
        return "reversal"
    else:
        # Check variance of segments
        seg_means = [seg1, seg2, seg3]
        if len(seg_means) > 1 and statistics.stdev(seg_means) > 8:
            return "fluctuating"
        return "consistent"


def _compute_domain_trend(scores: list[float]) -> str:
    """
    Compute trend for a single domain's score list.
    Compares first half average vs second half average.
    """
    if len(scores) < 4:
        return "stable"

    mid = len(scores) // 2
    first = statistics.mean(scores[:mid])
    second = statistics.mean(scores[mid:])
    diff = second - first

    if diff > 5:
        return "improving"  # Note: for symptom scores, "improving" means worsening symptoms
    elif diff < -5:
        return "declining"  # For symptoms, "declining" means symptoms decreasing
    return "stable"


def _identify_dominant_concern(
    anxiety_avg: float | None,
    depression_avg: float | None,
    stress_avg: float | None,
) -> tuple[str, str]:
    """Identify which domain is most elevated (highest average symptom score)."""
    candidates = []
    if anxiety_avg is not None:
        candidates.append(("anxiety", anxiety_avg, "القلق"))
    if depression_avg is not None:
        candidates.append(("depression", depression_avg, "الاكتئاب"))
    if stress_avg is not None:
        candidates.append(("stress", stress_avg, "الإجهاد"))

    if not candidates:
        return "", "لا توجد بيانات كافية"

    top = max(candidates, key=lambda c: c[1])
    if top[1] < 30:
        return "", "لا يوجد مصدر قلق مهيمن — جميع المؤشرات في النطاق الطبيعي"

    return top[0], top[2]


def _detect_weekly_pattern(window: list[DailyAnalysis]) -> tuple[bool, str]:
    """
    Detect if scores follow a weekly cyclical pattern.
    Groups scores by day-of-week and checks if certain days are consistently
    higher or lower than others.
    """
    from datetime import date as dt_date

    # Group by day of week (0=Monday, 6=Sunday)
    day_groups: dict[int, list[float]] = {i: [] for i in range(7)}
    day_names_ar = {
        0: "الإثنين", 1: "الثلاثاء", 2: "الأربعاء",
        3: "الخميس", 4: "الجمعة", 5: "السبت", 6: "الأحد",
    }

    for d in window:
        if d.wellbeing_score is not None:
            try:
                parsed = dt_date.fromisoformat(d.analysis_date)
                dow = parsed.weekday()
                day_groups[dow].append(d.wellbeing_score)
            except (ValueError, AttributeError):
                continue

    # Need at least 2 data points per day to detect pattern
    populated = {k: v for k, v in day_groups.items() if len(v) >= 2}
    if len(populated) < 5:
        return False, ""

    day_avgs = {k: statistics.mean(v) for k, v in populated.items()}
    overall_avg = statistics.mean(
        [score for scores in populated.values() for score in scores]
    )

    # Find days significantly above/below average
    high_days = [k for k, avg in day_avgs.items() if avg > overall_avg + 8]
    low_days = [k for k, avg in day_avgs.items() if avg < overall_avg - 8]

    if not high_days and not low_days:
        return False, ""

    parts = []
    if high_days:
        high_names = "، ".join(day_names_ar[d] for d in sorted(high_days))
        parts.append(f"حالتك النفسية تتحسن عادة أيام: {high_names}")
    if low_days:
        low_names = "، ".join(day_names_ar[d] for d in sorted(low_days))
        parts.append(f"حالتك النفسية تنخفض عادة أيام: {low_names}")

    return True, " | ".join(parts)


def _compute_domain_correlations(window: list[DailyAnalysis]) -> list[str]:
    """
    Detect co-movement between domains.
    If multiple domains are simultaneously elevated, flag potential co-morbidity.
    """
    correlations = []
    threshold = 50

    # Count days where multiple domains are co-elevated
    co_anx_dep = 0
    co_anx_str = 0
    co_dep_str = 0
    co_all = 0
    total_measured = 0

    for d in window:
        anx_high = d.anxiety_score is not None and d.anxiety_score > threshold
        dep_high = d.depression_score is not None and d.depression_score > threshold
        str_high = d.stress_score is not None and d.stress_score > threshold

        has_data = any([
            d.anxiety_score is not None,
            d.depression_score is not None,
            d.stress_score is not None,
        ])
        if has_data:
            total_measured += 1

        if anx_high and dep_high:
            co_anx_dep += 1
        if anx_high and str_high:
            co_anx_str += 1
        if dep_high and str_high:
            co_dep_str += 1
        if anx_high and dep_high and str_high:
            co_all += 1

    if total_measured < 5:
        return []

    ratio_threshold = 0.3

    if co_all / total_measured > ratio_threshold:
        correlations.append(
            "⚠️ ارتفاع متزامن في القلق والاكتئاب والإجهاد — "
            "يشير إلى حالة ضغط نفسي شامل. يُنصح بشدة بالتحدث مع متخصص."
        )
    else:
        if co_anx_dep / total_measured > ratio_threshold:
            correlations.append(
                "📊 ترابط بين القلق والاكتئاب — غالباً ما يرتفعان معاً. "
                "هذا نمط شائع قد يستفيد من تقنيات العلاج المعرفي السلوكي."
            )
        if co_anx_str / total_measured > ratio_threshold:
            correlations.append(
                "📊 ترابط بين القلق والإجهاد — الضغوط اليومية تغذي القلق. "
                "تنظيم الوقت وتقنيات الاسترخاء قد تساعد في كسر هذه الحلقة."
            )
        if co_dep_str / total_measured > ratio_threshold:
            correlations.append(
                "📊 ترابط بين الاكتئاب والإجهاد — الإجهاد المستمر قد يفاقم الاكتئاب. "
                "النشاط البدني والتواصل الاجتماعي قد يساعدان."
            )

    if not correlations:
        correlations.append(
            "المجالات الثلاثة (القلق، الاكتئاب، الإجهاد) تتحرك بشكل مستقل — "
            "لا يوجد ترابط ملحوظ بينها."
        )

    return correlations


def _classify_severity_trajectory(
    scores: list[float],
    avg_wellbeing: float,
    overall_trend: str,
    period_comparison: str,
) -> str:
    """
    Classify the 30-day severity trajectory into one of:
    - healthy: consistently in the healthy range
    - recovering: moved from elevated risk to lower risk
    - de-escalating: risk is decreasing
    - escalating: risk is increasing
    - chronic: sustained elevated risk without meaningful change
    """
    if avg_wellbeing >= 75 and overall_trend != "declining":
        return "healthy"

    if len(scores) >= 20:
        mid = len(scores) // 2
        first_avg = statistics.mean(scores[:mid])
        second_avg = statistics.mean(scores[mid:])

        # Recovering: started bad, now much better
        if first_avg < 50 and second_avg >= 60:
            return "recovering"

        # De-escalating: general improvement
        if second_avg - first_avg > 8:
            return "de-escalating"

        # Escalating: general worsening
        if first_avg - second_avg > 8:
            return "escalating"

        # Chronic: stuck in moderate-to-high risk
        if avg_wellbeing < 50 and abs(second_avg - first_avg) <= 8:
            return "chronic"

    # Fallback for shorter windows
    if overall_trend == "improving":
        return "de-escalating"
    elif overall_trend == "declining":
        return "escalating"
    elif avg_wellbeing < 50:
        return "chronic"

    return "healthy"


def _generate_thirty_day_recommendations(
    avg_wellbeing: float,
    anxiety_avg: float | None,
    depression_avg: float | None,
    stress_avg: float | None,
    overall_trend: str,
    trend_consistency: str,
    stability: str,
    severity_trajectory: str,
    period_comparison: str,
    dominant_concern: str,
    weekly_detected: bool,
    num_days: int,
) -> list[str]:
    """Generate comprehensive Arabic recommendations for the 30-day report."""
    recs = []

    # --- Trajectory-based primary recommendation ---
    if severity_trajectory == "healthy":
        recs.append(
            "✅ حالتك النفسية جيدة ومستقرة خلال الثلاثين يوماً الماضية. "
            "استمر في الحفاظ على نمط حياتك الحالي."
        )
    elif severity_trajectory == "recovering":
        recs.append(
            "💚 تظهر مؤشرات تعافٍ واضحة! حالتك تحسنت بشكل ملحوظ مقارنة بالأسبوعين الأولين. "
            "استمر في ما تفعله وحافظ على الروتين الإيجابي."
        )
    elif severity_trajectory == "de-escalating":
        recs.append(
            "🟢 هناك تحسن تدريجي في حالتك النفسية. الاتجاه إيجابي! "
            "ننصح بالاستمرار ومراقبة التقدم."
        )
    elif severity_trajectory == "escalating":
        recs.append(
            "🔴 المؤشرات تتجه نحو التصاعد خلال الثلاثين يوماً. "
            "يُنصح بشدة بالتحدث مع متخصص في الصحة النفسية في أقرب وقت."
        )
    elif severity_trajectory == "chronic":
        recs.append(
            "🟠 المؤشرات تشير إلى ضغط نفسي مستمر دون تحسن ملحوظ على مدى 30 يوماً. "
            "هذا النمط المزمن يستدعي تدخلاً متخصصاً. يُرجى التواصل مع معالج نفسي."
        )

    # --- Cross-period insight ---
    if period_comparison == "improved" and num_days >= 20:
        recs.append(
            "📈 مقارنة الفترتين تُظهر تحسناً بين النصف الأول والنصف الثاني. "
            "هذا مؤشر إيجابي على فعالية ما تقوم به."
        )
    elif period_comparison == "declined" and num_days >= 20:
        recs.append(
            "📉 مقارنة الفترتين تُظهر تراجعاً. "
            "حاول تحديد ما تغير في حياتك مؤخراً وما قد يكون السبب."
        )

    # --- Domain-specific (deeper than 15-day) ---
    if anxiety_avg is not None and anxiety_avg > 60:
        recs.append(
            "📊 مؤشر القلق مرتفع بشكل مستمر. ننصح بـ:\n"
            "    • تمارين التنفس العميق يومياً (4-7-8)\n"
            "    • تقليل الكافيين\n"
            "    • تقنيات التأمل والاسترخاء التدريجي للعضلات"
        )
    elif anxiety_avg is not None and anxiety_avg > 40:
        recs.append(
            "📊 مؤشر القلق متوسط. تمارين التنفس والاسترخاء قد تساعد في تخفيفه."
        )

    if depression_avg is not None and depression_avg > 60:
        recs.append(
            "📊 مؤشر الاكتئاب مرتفع بشكل مستمر. ننصح بـ:\n"
            "    • النشاط البدني المنتظم (30 دقيقة يومياً)\n"
            "    • التواصل الاجتماعي مع أشخاص داعمين\n"
            "    • الحفاظ على روتين نوم منتظم\n"
            "    • التحدث مع متخصص إذا استمر الوضع"
        )
    elif depression_avg is not None and depression_avg > 40:
        recs.append(
            "📊 مؤشر الاكتئاب متوسط. النشاط البدني والتواصل الاجتماعي قد يساعدان."
        )

    if stress_avg is not None and stress_avg > 60:
        recs.append(
            "📊 مؤشر الإجهاد مرتفع بشكل مستمر. ننصح بـ:\n"
            "    • تنظيم الوقت وتحديد الأولويات\n"
            "    • أخذ فترات راحة قصيرة خلال اليوم\n"
            "    • تقليل المهام غير الضرورية\n"
            "    • ممارسة هواية مفضلة بانتظام"
        )
    elif stress_avg is not None and stress_avg > 40:
        recs.append(
            "📊 مؤشر الإجهاد متوسط. حاول تنظيم وقتك وتقليل المهام غير الضرورية."
        )

    # --- Stability advice ---
    if stability == "highly_variable":
        recs.append(
            "📊 مزاجك متذبذب بشدة خلال الثلاثين يوماً. ننصح بـ:\n"
            "    • الحفاظ على روتين يومي ثابت\n"
            "    • تسجيل الأحداث المرتبطة بتقلبات المزاج\n"
            "    • النوم والاستيقاظ في أوقات ثابتة"
        )

    # --- Weekly pattern advice ---
    if weekly_detected:
        recs.append(
            "📅 تم اكتشاف نمط أسبوعي في حالتك النفسية. "
            "حاول تنظيم أنشطة إيجابية في الأيام التي تنخفض فيها حالتك عادة."
        )

    # --- Dominant concern ---
    if dominant_concern and severity_trajectory not in ("healthy",):
        domain_label = DOMAIN_NAMES_AR.get(dominant_concern, dominant_concern)
        recs.append(
            f"🎯 المجال الأكثر ارتفاعاً هو: {domain_label}. "
            "ننصح بالتركيز على هذا المجال بشكل خاص في الفترة القادمة."
        )

    # --- Trend consistency ---
    if trend_consistency == "reversal":
        recs.append(
            "🔄 لاحظنا انعكاساً في اتجاه حالتك النفسية خلال الشهر. "
            "هذا يستدعي متابعة دقيقة لفهم الأسباب."
        )

    return recs

