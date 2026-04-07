"""
MindMate Analysis Engine - Storage Layer
JSON file-based persistence with clean data models.
"""

import json
import os
from dataclasses import asdict
from models import (
    UserProfile, MoodEntry, QuestionnaireResponse,
    DailyAnalysis, FifteenDayAnalysis, ThirtyDayAnalysis, AdaptiveState
)

DEFAULT_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class Storage:
    """JSON file-based storage for all MindMate data."""

    def __init__(self, data_dir: str | None = None):
        self.data_dir = data_dir or DEFAULT_DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)

    def _filepath(self, filename: str) -> str:
        return os.path.join(self.data_dir, filename)

    def _load_json(self, filename: str):
        path = self._filepath(filename)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_json(self, filename: str, data):
        path = self._filepath(filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # --- User ---
    def save_user(self, user: UserProfile):
        data = self._load_json("users.json")
        if not isinstance(data, dict): data = {}
        data[user.user_id] = asdict(user)
        self._save_json("users.json", data)

    def load_user(self, user_id: str) -> UserProfile | None:
        data = self._load_json("users.json")
        if user_id in data: return UserProfile(**data[user_id])
        return None

    # --- Mood ---
    def save_mood_entry(self, entry: MoodEntry):
        data = self._load_json("mood_entries.json")
        if not isinstance(data, list): data = []
        data.append(asdict(entry))
        self._save_json("mood_entries.json", data)

    def load_mood_entries(self, user_id: str, date_str: str | None = None) -> list[MoodEntry]:
        data = self._load_json("mood_entries.json")
        if not isinstance(data, list): return []
        entries = [MoodEntry(**d) for d in data if d["user_id"] == user_id]
        if date_str: entries = [e for e in entries if e.entry_date == date_str]
        return entries

    def load_all_mood_entries(self, user_id: str) -> list[MoodEntry]:
        return self.load_mood_entries(user_id)

    # --- Questionnaire Responses ---
    def save_questionnaire_response(self, resp: QuestionnaireResponse):
        data = self._load_json("questionnaire_responses.json")
        if not isinstance(data, list): data = []
        data.append(asdict(resp))
        self._save_json("questionnaire_responses.json", data)

    def load_questionnaire_responses(self, user_id: str, date_str: str | None = None) -> list[QuestionnaireResponse]:
        data = self._load_json("questionnaire_responses.json")
        if not isinstance(data, list): return []
        resps = [QuestionnaireResponse(**d) for d in data if d["user_id"] == user_id]
        if date_str: resps = [r for r in resps if r.response_date == date_str]
        return resps

    def load_all_questionnaire_responses(self, user_id: str) -> list[QuestionnaireResponse]:
        return self.load_questionnaire_responses(user_id)

    # --- Daily Analysis ---
    def save_daily_analysis(self, analysis: DailyAnalysis):
        data = self._load_json("daily_analyses.json")
        if not isinstance(data, list): data = []
        found = False
        for i, d in enumerate(data):
            if d["analysis_date"] == analysis.analysis_date and d["user_id"] == analysis.user_id:
                data[i] = asdict(analysis)
                found = True
                break
        if not found: data.append(asdict(analysis))
        self._save_json("daily_analyses.json", data)

    def load_daily_analyses(self, user_id: str) -> list[DailyAnalysis]:
        data = self._load_json("daily_analyses.json")
        if not isinstance(data, list): return []
        return [DailyAnalysis(**d) for d in data if d["user_id"] == user_id]

    # --- 15-Day Analysis ---
    def save_fifteen_day_analysis(self, analysis: FifteenDayAnalysis):
        data = self._load_json("fifteen_day_analyses.json")
        if not isinstance(data, list): data = []
        data.append(asdict(analysis))
        self._save_json("fifteen_day_analyses.json", data)

    def load_fifteen_day_analyses(self, user_id: str) -> list[FifteenDayAnalysis]:
        data = self._load_json("fifteen_day_analyses.json")
        if not isinstance(data, list): return []
        return [FifteenDayAnalysis(**d) for d in data if d["user_id"] == user_id]

    # --- 30-Day Analysis ---
    def save_thirty_day_analysis(self, analysis: ThirtyDayAnalysis):
        data = self._load_json("thirty_day_analyses.json")
        if not isinstance(data, list): data = []
        data.append(asdict(analysis))
        self._save_json("thirty_day_analyses.json", data)

    def load_thirty_day_analyses(self, user_id: str) -> list[ThirtyDayAnalysis]:
        data = self._load_json("thirty_day_analyses.json")
        if not isinstance(data, list): return []
        return [ThirtyDayAnalysis(**d) for d in data if d["user_id"] == user_id]

    # --- Adaptive State ---
    def save_adaptive_state(self, state: AdaptiveState):
        data = self._load_json("adaptive_state.json")
        if not isinstance(data, dict): data = {}
        data[state.user_id] = asdict(state)
        self._save_json("adaptive_state.json", data)

    def load_adaptive_state(self, user_id: str) -> AdaptiveState | None:
        data = self._load_json("adaptive_state.json")
        if user_id in data: return AdaptiveState(**data[user_id])
        return None

    # --- Clear ---
    def clear_all_data(self):
        files = ["users.json", "mood_entries.json", "questionnaire_responses.json",
                 "daily_analyses.json", "fifteen_day_analyses.json",
                 "thirty_day_analyses.json", "adaptive_state.json"]
        for f in files:
            p = self._filepath(f)
            if os.path.exists(p): os.remove(p)

    def clear_user_data(self, user_id: str):
        for fn in ["mood_entries.json", "questionnaire_responses.json",
                    "daily_analyses.json", "fifteen_day_analyses.json",
                    "thirty_day_analyses.json"]:
            data = self._load_json(fn)
            if isinstance(data, list):
                data = [d for d in data if d.get("user_id") != user_id]
                self._save_json(fn, data)
        for fn in ["adaptive_state.json", "users.json"]:
            data = self._load_json(fn)
            if isinstance(data, dict) and user_id in data:
                del data[user_id]
                self._save_json(fn, data)
