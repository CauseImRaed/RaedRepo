"""
MindMate Analysis Engine - Data Models
All data structures used throughout the system.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from enum import Enum


class MoodLevel(Enum):
    """Mood levels mapped to numeric values (1-5)."""
    VERY_BAD = 1    # سيء جداً
    BAD = 2         # سيء
    NEUTRAL = 3     # محايد
    GOOD = 4        # جيد
    VERY_GOOD = 5   # جيد جداً


class QuestionnaireType(Enum):
    """Supported questionnaire types."""
    GAD7 = "GAD-7"
    PHQ9 = "PHQ-9"
    PSS10 = "PSS-10"


class RiskLevel(Enum):
    """Mental health risk classification."""
    HEALTHY = "healthy"
    MILD = "mild"
    MODERATE = "moderate"
    HIGH = "high"


@dataclass
class MoodEntry:
    """A single mood entry submitted by the user."""
    entry_id: str
    user_id: str
    entry_date: str          # ISO format date string YYYY-MM-DD
    mood_value: int          # 1-5
    mood_label: str          # Arabic label
    note: Optional[str] = None  # Optional text explanation (stored, not analyzed)
    timestamp: str = ""      # ISO format datetime

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


@dataclass
class QuestionItem:
    """A single question from a standardized questionnaire."""
    question_id: str
    questionnaire_type: str       # GAD7, PHQ9, PSS10
    question_index: int           # Position within the original questionnaire
    text_ar: str                  # Arabic question text
    options_ar: list              # Arabic answer options
    option_scores: list           # Numeric scores for each option
    is_reverse_scored: bool = False


@dataclass
class QuestionnaireResponse:
    """A user's response to a single questionnaire question."""
    response_id: str
    user_id: str
    question_id: str
    questionnaire_type: str
    question_index: int
    answer_index: int             # Index of chosen option (0-based)
    answer_value: int             # Numeric score of the chosen answer
    response_date: str            # ISO format date string
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


@dataclass
class DailyAnalysis:
    """Analysis result for a single day."""
    analysis_date: str
    user_id: str
    mood_score: Optional[float] = None          # 0-100, higher = better
    mood_entry_count: int = 0
    anxiety_score: Optional[float] = None       # 0-100 normalized GAD-7 (higher = more anxiety)
    depression_score: Optional[float] = None    # 0-100 normalized PHQ-9
    stress_score: Optional[float] = None        # 0-100 normalized PSS-10
    wellbeing_score: Optional[float] = None     # 0-100 combined (higher = better)
    risk_level: str = ""
    risk_label_ar: str = ""
    report_ar: str = ""


@dataclass
class FifteenDayAnalysis:
    """Summary analysis over a 15-day window."""
    user_id: str
    start_date: str
    end_date: str
    average_wellbeing: float = 0.0
    trend: str = ""                    # "improving", "declining", "stable"
    trend_ar: str = ""
    stability: str = ""               # "stable", "variable", "highly_variable"
    stability_ar: str = ""
    risk_level: str = ""
    risk_label_ar: str = ""
    anxiety_avg: Optional[float] = None
    depression_avg: Optional[float] = None
    stress_avg: Optional[float] = None
    daily_scores: list = field(default_factory=list)
    recommendations_ar: list = field(default_factory=list)
    adaptive_adjustments_ar: list = field(default_factory=list)
    report_ar: str = ""


@dataclass
class ThirtyDayAnalysis:
    """Comprehensive 30-day analysis — deeper than the 15-day report."""
    user_id: str
    start_date: str
    end_date: str

    # --- Overall Scores ---
    average_wellbeing: float = 0.0
    risk_level: str = ""
    risk_label_ar: str = ""

    # --- Cross-Period Comparison (first 15 vs second 15) ---
    first_half_wellbeing: float = 0.0
    second_half_wellbeing: float = 0.0
    period_comparison: str = ""          # "improved", "declined", "stable"
    period_comparison_ar: str = ""
    improvement_percentage: float = 0.0  # +/- percentage change

    # --- Trend Analysis (more granular than 15-day) ---
    overall_trend: str = ""              # "improving", "declining", "stable"
    overall_trend_ar: str = ""
    trend_consistency: str = ""          # "consistent", "fluctuating", "reversal"
    trend_consistency_ar: str = ""

    # --- Stability Metrics ---
    stability: str = ""
    stability_ar: str = ""
    worst_day_score: float = 0.0
    best_day_score: float = 0.0
    score_range: float = 0.0            # best - worst

    # --- Domain Deep Dive ---
    anxiety_avg: Optional[float] = None
    depression_avg: Optional[float] = None
    stress_avg: Optional[float] = None
    anxiety_trend: str = ""
    depression_trend: str = ""
    stress_trend: str = ""
    anxiety_trend_ar: str = ""
    depression_trend_ar: str = ""
    stress_trend_ar: str = ""
    dominant_concern: str = ""           # which domain is most elevated
    dominant_concern_ar: str = ""

    # --- Weekly Pattern Detection ---
    weekly_pattern_detected: bool = False
    weekly_pattern_ar: str = ""

    # --- Domain Correlation ---
    domain_correlation_ar: list = field(default_factory=list)

    # --- Score History ---
    daily_scores: list = field(default_factory=list)

    # --- Comprehensive Recommendations ---
    recommendations_ar: list = field(default_factory=list)
    adaptive_adjustments_ar: list = field(default_factory=list)

    # --- Severity Trajectory ---
    severity_trajectory: str = ""        # "escalating", "de-escalating", "chronic", "recovering"
    severity_trajectory_ar: str = ""

    report_ar: str = ""


@dataclass
class AdaptiveState:
    """Tracks the adaptive questionnaire distribution state."""
    user_id: str
    # Current distribution weights (must sum to 1.0)
    gad7_weight: float = 0.333
    phq9_weight: float = 0.333
    pss10_weight: float = 0.334
    # Track which questions have been asked in the current cycle
    asked_question_ids: list = field(default_factory=list)
    # Day counter for question delivery timing
    last_question_day: str = ""
    # Number of questions delivered so far
    questions_delivered_count: int = 0


@dataclass
class UserProfile:
    """Simple user profile for the prototype."""
    user_id: str
    name: str = "مستخدم"   # Default Arabic name
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
