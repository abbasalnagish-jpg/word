"""Flet API data access + quick-complete index.

The data file assets/flet_api.json is generated at build time by
gen_api_data.py from the real Flet 1.1.4 introspection references
(613 mobile classes, 134 enums) — never hand-typed.
"""

import bisect
import json
import os
import re

POPULAR = [
    "Text",
    "Row",
    "Column",
    "Container",
    "TextField",
    "ElevatedButton",
    "FilledButton",
    "IconButton",
    "Icon",
    "Image",
    "ListView",
    "AppBar",
    "Checkbox",
    "Switch",
    "Slider",
    "Dropdown",
    "ProgressBar",
    "Card",
    "Stack",
    "GridView",
]

_FT_PREFIX_RE = re.compile(r"ft\.([A-Za-z_][A-Za-z0-9_]*)?$")


def default_data_path() -> str:
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "assets", "flet_api.json"
    )


def ft_prefix_at(text: str, cursor: int):
    """If the text before `cursor` ends with `ft.` or `ft.<prefix>`, return
    (prefix, start_index_of_ft). Otherwise return None."""
    before = text[:cursor]
    m = _FT_PREFIX_RE.search(before)
    if not m:
        return None
    # the char before "ft." must not be part of a longer identifier
    start = m.start()
    if start > 0 and (before[start - 1].isalnum() or before[start - 1] in "_."):
        return None
    return (m.group(1) or ""), start


class CompletionDB:
    def __init__(self, path: str | None = None):
        path = path or default_data_path()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.meta = data.get("meta", {})
        self.classes: dict = data.get("classes", {})
        self.enums: dict = data.get("enums", {})
        self.names = sorted(self.classes.keys())
        self._lower = [n.lower() for n in self.names]

    # -- counts ------------------------------------------------------------
    @property
    def class_count(self) -> int:
        return len(self.classes)

    @property
    def enum_count(self) -> int:
        return len(self.enums)

    # -- quick-complete ------------------------------------------------------
    def suggest(self, prefix: str, limit: int = 10) -> list:
        if not prefix:
            return [n for n in POPULAR if n in self.classes][:limit]
        i = bisect.bisect_left(self.names, prefix)
        out = []
        while i < len(self.names) and self.names[i].startswith(prefix) and len(out) < limit:
            out.append(self.names[i])
            i += 1
        if not out:  # case-insensitive fallback
            low = prefix.lower()
            j = bisect.bisect_left(self._lower, low)
            while (
                j < len(self.names)
                and self._lower[j].startswith(low)
                and len(out) < limit
            ):
                out.append(self.names[j])
                j += 1
        return out

    def search_classes(self, query: str, limit: int = 200) -> list:
        q = (query or "").strip().lower()
        if not q:
            return self.names[:limit]
        starts = [n for n in self.names if n.lower().startswith(q)]
        contains = [n for n in self.names if q in n.lower() and n not in starts]
        return (starts + contains)[:limit]

    # -- detail ---------------------------------------------------------------
    def get_class(self, name: str) -> dict | None:
        return self.classes.get(name)

    def enum_values(self, enum_name: str) -> list:
        return self.enums.get(enum_name, [])

    def enums_in_type(self, type_str: str) -> list:
        """Enum names from self.enums that appear inside a type string."""
        if not type_str:
            return []
        return [e for e in self.enums if re.search(rf"\b{re.escape(e)}\b", type_str)]
