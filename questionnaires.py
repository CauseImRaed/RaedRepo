"""
MindMate Analysis Engine - Questionnaire Definitions
Standard questionnaires: GAD-7, PHQ-9, PSS-10 with Arabic text.

NOTE: This prototype is for educational and research purposes only.
The questionnaire items below are Arabic paraphrases inspired by the
validated clinical instruments. They preserve the original scoring
intent and meaning. For clinical use, official licensed translations
must be obtained from the respective copyright holders.
"""

from models import QuestionItem

# Standard Likert options for GAD-7 and PHQ-9
# "Over the last 2 weeks, how often have you been bothered by..."
LIKERT_4_OPTIONS_AR = [
    "أبداً",              # Not at all (0)
    "عدة أيام",           # Several days (1)
    "أكثر من نصف الأيام",  # More than half the days (2)
    "تقريباً كل يوم",     # Nearly every day (3)
]
LIKERT_4_SCORES = [0, 1, 2, 3]

# PSS-10 options (frequency over the last month)
PSS_OPTIONS_AR = [
    "أبداً",          # Never (0)
    "نادراً",         # Almost never (1)
    "أحياناً",        # Sometimes (2)
    "غالباً",         # Fairly often (3)
    "دائماً",         # Very often (4)
]
PSS_SCORES = [0, 1, 2, 3, 4]
PSS_REVERSE_SCORES = [4, 3, 2, 1, 0]


def build_gad7_items() -> list[QuestionItem]:
    """
    GAD-7 (Generalized Anxiety Disorder 7-item scale)
    Scoring: 0-4 minimal, 5-9 mild, 10-14 moderate, 15-21 severe
    Total range: 0-21
    """
    questions_ar = [
        "الشعور بالعصبية أو القلق أو التوتر الشديد",
        "عدم القدرة على التوقف عن القلق أو السيطرة عليه",
        "القلق المفرط بشأن أمور مختلفة",
        "صعوبة في الاسترخاء",
        "الشعور بالتهيج وعدم القدرة على الجلوس بهدوء",
        "الانزعاج أو الغضب بسهولة",
        "الشعور بالخوف وكأن شيئاً مريعاً سيحدث",
    ]

    items = []
    for i, q_text in enumerate(questions_ar):
        items.append(QuestionItem(
            question_id=f"GAD7_{i+1}",
            questionnaire_type="GAD7",
            question_index=i + 1,
            text_ar=f"خلال الأسبوعين الماضيين، كم مرة أزعجك: {q_text}؟",
            options_ar=LIKERT_4_OPTIONS_AR.copy(),
            option_scores=LIKERT_4_SCORES.copy(),
            is_reverse_scored=False,
        ))
    return items


def build_phq9_items() -> list[QuestionItem]:
    """
    PHQ-9 (Patient Health Questionnaire 9-item)
    Scoring: 0-4 minimal, 5-9 mild, 10-14 moderate, 15-19 moderately severe, 20-27 severe
    Total range: 0-27
    """
    questions_ar = [
        "قلة الاهتمام أو المتعة في ممارسة الأنشطة",
        "الشعور بالإحباط أو الاكتئاب أو اليأس",
        "صعوبة في النوم أو البقاء نائماً، أو النوم أكثر من اللازم",
        "الشعور بالتعب أو قلة الطاقة",
        "فقدان الشهية أو الإفراط في الأكل",
        "الشعور بالسوء تجاه نفسك، أو أنك فاشل، أو أنك خذلت نفسك أو عائلتك",
        "صعوبة في التركيز، مثل قراءة الصحيفة أو مشاهدة التلفاز",
        "التحرك أو التحدث ببطء ملحوظ، أو العكس: التوتر والحركة أكثر من المعتاد",
        "أفكار بأنك ستكون أفضل حالاً لو لم تكن موجوداً، أو أفكار بإيذاء نفسك",
    ]

    items = []
    for i, q_text in enumerate(questions_ar):
        items.append(QuestionItem(
            question_id=f"PHQ9_{i+1}",
            questionnaire_type="PHQ9",
            question_index=i + 1,
            text_ar=f"خلال الأسبوعين الماضيين، كم مرة أزعجك: {q_text}؟",
            options_ar=LIKERT_4_OPTIONS_AR.copy(),
            option_scores=LIKERT_4_SCORES.copy(),
            is_reverse_scored=False,
        ))
    return items


def build_pss10_items() -> list[QuestionItem]:
    """
    PSS-10 (Perceived Stress Scale 10-item)
    Items 4, 5, 7, 8 are reverse-scored (positively stated)
    Total range: 0-40
    Scoring: 0-13 low stress, 14-26 moderate stress, 27-40 high stress
    """
    questions_ar = [
        # 1. Upset because of something unexpected
        "خلال الشهر الماضي، كم مرة شعرت بالانزعاج بسبب حدوث شيء غير متوقع؟",
        # 2. Unable to control important things
        "خلال الشهر الماضي، كم مرة شعرت بعدم قدرتك على السيطرة على الأمور المهمة في حياتك؟",
        # 3. Felt nervous and stressed
        "خلال الشهر الماضي، كم مرة شعرت بالتوتر والضغط النفسي؟",
        # 4. (Reverse) Felt confident about handling problems
        "خلال الشهر الماضي، كم مرة شعرت بالثقة في قدرتك على التعامل مع مشاكلك الشخصية؟",
        # 5. (Reverse) Felt things were going your way
        "خلال الشهر الماضي، كم مرة شعرت أن الأمور تسير كما تريد؟",
        # 6. Could not cope with all the things
        "خلال الشهر الماضي، كم مرة شعرت أنك لا تستطيع التعامل مع كل ما يجب عليك فعله؟",
        # 7. (Reverse) Able to control irritations
        "خلال الشهر الماضي، كم مرة استطعت السيطرة على مصادر الإزعاج في حياتك؟",
        # 8. (Reverse) Felt on top of things
        "خلال الشهر الماضي، كم مرة شعرت أنك مسيطر على أمورك؟",
        # 9. Angered by things outside control
        "خلال الشهر الماضي، كم مرة شعرت بالغضب بسبب أمور خارجة عن سيطرتك؟",
        # 10. Felt difficulties piling up
        "خلال الشهر الماضي، كم مرة شعرت أن الصعوبات تتراكم لدرجة لا تستطيع التغلب عليها؟",
    ]

    # Items 4, 5, 7, 8 are reverse-scored (indices 3, 4, 6, 7)
    reverse_indices = {3, 4, 6, 7}

    items = []
    for i, q_text in enumerate(questions_ar):
        is_reverse = i in reverse_indices
        items.append(QuestionItem(
            question_id=f"PSS10_{i+1}",
            questionnaire_type="PSS10",
            question_index=i + 1,
            text_ar=q_text,
            options_ar=PSS_OPTIONS_AR.copy(),
            option_scores=PSS_REVERSE_SCORES.copy() if is_reverse else PSS_SCORES.copy(),
            is_reverse_scored=is_reverse,
        ))
    return items


def get_all_questions() -> dict[str, list[QuestionItem]]:
    """Return all questionnaire items grouped by type."""
    return {
        "GAD7": build_gad7_items(),
        "PHQ9": build_phq9_items(),
        "PSS10": build_pss10_items(),
    }


def get_question_by_id(question_id: str) -> QuestionItem | None:
    """Look up a question by its ID."""
    all_q = get_all_questions()
    for q_type, items in all_q.items():
        for item in items:
            if item.question_id == question_id:
                return item
    return None


# Questionnaire metadata
QUESTIONNAIRE_INFO = {
    "GAD7": {
        "name_ar": "مقياس اضطراب القلق العام (GAD-7)",
        "name_short_ar": "القلق",
        "max_score": 21,
        "item_count": 7,
        "severity_thresholds": [
            (0, 4, "طبيعي", "minimal"),
            (5, 9, "قلق خفيف", "mild"),
            (10, 14, "قلق متوسط", "moderate"),
            (15, 21, "قلق شديد", "severe"),
        ],
    },
    "PHQ9": {
        "name_ar": "مقياس صحة المريض للاكتئاب (PHQ-9)",
        "name_short_ar": "الاكتئاب",
        "max_score": 27,
        "item_count": 9,
        "severity_thresholds": [
            (0, 4, "طبيعي", "minimal"),
            (5, 9, "اكتئاب خفيف", "mild"),
            (10, 14, "اكتئاب متوسط", "moderate"),
            (15, 19, "اكتئاب متوسط-شديد", "moderately_severe"),
            (20, 27, "اكتئاب شديد", "severe"),
        ],
    },
    "PSS10": {
        "name_ar": "مقياس الإجهاد المُدرَك (PSS-10)",
        "name_short_ar": "الإجهاد",
        "max_score": 40,
        "item_count": 10,
        "severity_thresholds": [
            (0, 13, "إجهاد منخفض", "low"),
            (14, 26, "إجهاد متوسط", "moderate"),
            (27, 40, "إجهاد مرتفع", "high"),
        ],
    },
}
