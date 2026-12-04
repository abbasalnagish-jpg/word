"""Persistent user settings for Code Zone IDE (settings.json)."""

import json
import os

MIN_FONT_SIZE = 12
MAX_FONT_SIZE = 24


class Settings:
    def __init__(self, theme="dark", font_size=14, word_wrap=True, autosave=True):
        self.theme = theme if theme in ("dark", "light") else "dark"
        self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(font_size)))
        self.word_wrap = bool(word_wrap)
        self.autosave = bool(autosave)
        self._path = None

    # -- persistence -----------------------------------------------------
    @classmethod
    def load(cls, storage_root: str) -> "Settings":
        path = os.path.join(storage_root, "settings.json")
        data = {}
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = {}
        s = cls(
            theme=data.get("theme", "dark"),
            font_size=data.get("font_size", 14),
            word_wrap=data.get("word_wrap", True),
            autosave=data.get("autosave", True),
        )
        s._path = path
        return s

    def save(self) -> None:
        if not self._path:
            return
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "theme": self.theme,
                    "font_size": self.font_size,
                    "word_wrap": self.word_wrap,
                    "autosave": self.autosave,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

    def to_dict(self):
        return {
            "theme": self.theme,
            "font_size": self.font_size,
            "word_wrap": self.word_wrap,
            "autosave": self.autosave,
        }
