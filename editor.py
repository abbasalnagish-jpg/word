"""Editor tabs: one multiline monospace TextField per open file.

Features: dirty tracking, autosave (on tab switch / on blur, per settings),
find & replace with match count, go-to-line via TextField.selection, and a
cursor helper used by the completion strip and API-browser inserts.
"""

import os

import flet as ft

import highlight


class EditorTab:
    def __init__(self, project: str, relpath: str, content: str, font_size: int):
        self.project = project
        self.relpath = relpath
        self.name = relpath.replace("\\", "/").split("/")[-1]
        self.saved_content = content
        self.font_size = font_size
        # "edit" shows the plain TextField; "highlight" shows the colored
        # read-only view (Flet cannot color text inside a TextField).
        self.mode = "edit"
        self.field = ft.TextField(
            value=content,
            multiline=True,
            min_lines=1,
            expand=True,
            text_size=font_size,
            text_style=ft.TextStyle(font_family="monospace"),
            border=ft.InputBorder.NONE,
            hint_text="Start typing Python… (tip: type ft. for Flet classes)",
        )

    def highlight_view(self, dark: bool, word_wrap: bool):
        """The colored read-only view of the current content."""
        return highlight.build_view(
            self.content, self.font_size, dark=dark, word_wrap=word_wrap
        )

    @property
    def dirty(self) -> bool:
        return (self.field.value or "") != self.saved_content

    @property
    def content(self) -> str:
        return self.field.value or ""

    def cursor_offset(self) -> int:
        sel = self.field.selection
        if sel is not None and sel.extent_offset is not None:
            return max(0, min(sel.extent_offset, len(self.content)))
        return len(self.content)

    def set_cursor(self, offset: int) -> None:
        offset = max(0, min(offset, len(self.content)))
        self.field.selection = ft.TextSelection(offset, offset)

    def insert_at_cursor(self, text: str) -> None:
        pos = self.cursor_offset()
        value = self.content
        self.field.value = value[:pos] + text + value[pos:]
        self.set_cursor(pos + len(text))

    def goto_line(self, line_no: int) -> bool:
        lines = self.content.split("\n")
        if line_no < 1 or line_no > len(lines):
            return False
        offset = sum(len(line) + 1 for line in lines[: line_no - 1])
        self.set_cursor(offset)
        return True


class EditorManager:
    def __init__(self, storage, settings):
        self.storage = storage
        self.settings = settings
        self.tabs: list[EditorTab] = []
        self.active: EditorTab | None = None
        # callbacks assigned by the app shell
        self.on_state_changed = lambda: None  # tabs opened/closed/switched/dirtied
        self.on_text_changed = lambda tab: None  # keystrokes (completion strip)

    # -- tab lifecycle ----------------------------------------------------
    def open_file(self, project: str, relpath: str) -> EditorTab:
        for tab in self.tabs:
            if tab.project == project and tab.relpath == relpath:
                self.switch_to(tab)
                return tab
        content = self.storage.read_file(project, relpath)
        tab = EditorTab(project, relpath, content, self.settings.font_size)
        tab.field.on_change = lambda e, t=tab: self._changed(t)
        tab.field.on_blur = lambda e, t=tab: self._blurred(t)
        self.tabs.append(tab)
        self.switch_to(tab)
        return tab

    def switch_to(self, tab: EditorTab) -> None:
        if self.active is not None and self.active is not tab:
            self._autosave(self.active)
        self.active = tab
        self.on_state_changed()

    def close_tab(self, tab: EditorTab, force: bool = False) -> str:
        """Returns "closed" or "needs_confirm" (dirty tab, autosave off)."""
        if tab.dirty and not self.settings.autosave and not force:
            return "needs_confirm"
        if tab.dirty:
            self.save_tab(tab)
        self.tabs.remove(tab)
        if self.active is tab:
            self.active = self.tabs[-1] if self.tabs else None
        self.on_state_changed()
        return "closed"

    def close_all(self) -> None:
        for tab in list(self.tabs):
            if tab.dirty:
                self.save_tab(tab)
        self.tabs.clear()
        self.active = None
        self.on_state_changed()

    # -- persistence ---------------------------------------------------------
    def save_tab(self, tab: EditorTab) -> None:
        self.storage.write_file(tab.project, tab.relpath, tab.content)
        tab.saved_content = tab.content
        self.on_state_changed()

    def save_all(self) -> int:
        count = 0
        for tab in self.tabs:
            if tab.dirty:
                self.save_tab(tab)
                count += 1
        return count

    def _autosave(self, tab: EditorTab) -> None:
        if self.settings.autosave and tab.dirty:
            self.save_tab(tab)

    def _blurred(self, tab: EditorTab) -> None:
        self._autosave(tab)

    def _changed(self, tab: EditorTab) -> None:
        self.on_state_changed()
        self.on_text_changed(tab)

    # -- find & replace (active tab) ------------------------------------------
    def find_count(self, tab: EditorTab, term: str) -> int:
        if not term:
            return 0
        return tab.content.count(term)

    def find_next(self, tab: EditorTab, term: str):
        """Select the next occurrence after the cursor (wrapping).
        Returns (found: bool, total_matches: int)."""
        if not term:
            return False, 0
        text = tab.content
        total = text.count(term)
        if total == 0:
            return False, 0
        start = tab.cursor_offset()
        idx = text.find(term, start)
        if idx == -1:
            idx = text.find(term, 0)
        tab.field.selection = ft.TextSelection(idx, idx + len(term))
        return True, total

    def replace_selection_or_next(self, tab: EditorTab, term: str, repl: str):
        """If the current selection equals `term`, replace it; then find next.
        Returns (replaced: bool, total_matches_after: int)."""
        if not term:
            return False, 0
        sel = tab.field.selection
        replaced = False
        if sel is not None:
            a, b = sorted([sel.base_offset or 0, sel.extent_offset or 0])
            if tab.content[a:b] == term:
                tab.field.value = tab.content[:a] + repl + tab.content[b:]
                tab.set_cursor(a + len(repl))
                replaced = True
        _found, total = self.find_next(tab, term)
        return replaced, total

    def replace_all(self, tab: EditorTab, term: str, repl: str) -> int:
        if not term:
            return 0
        count = tab.content.count(term)
        if count:
            tab.field.value = tab.content.replace(term, repl)
            self.on_state_changed()
        return count

    # -- view mode --------------------------------------------------------------
    def toggle_mode(self, tab: EditorTab) -> str:
        tab.mode = "highlight" if tab.mode == "edit" else "edit"
        self.on_state_changed()
        return tab.mode

    # -- settings ---------------------------------------------------------------
    def apply_font_size(self, size: int) -> None:
        for tab in self.tabs:
            tab.font_size = size
            tab.field.text_size = size
