"""Code Zone IDE — a mobile Python & Flet code editor (Flet 1.1.4).

Entry point and app shell only: view builders and event wiring.
Logic lives in storage.py / editor.py / runner.py / completion.py /
templates.py / settings.py.
"""

import os

import flet as ft

import completion
import runner
from completion import CompletionDB
from editor import EditorManager
from settings import Settings
from storage import Storage, StorageError
from templates import FILE_TEMPLATES, PROJECT_TEMPLATES

APP_TITLE = "Code Zone IDE"


class IDEApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.storage = Storage()
        self.settings = Settings.load(self.storage.root)
        self.db = CompletionDB()
        self.editor = EditorManager(self.storage, self.settings)
        self.editor.on_state_changed = self._editor_state_changed
        self.editor.on_text_changed = self._text_changed
        self.project: str | None = None
        self._api_return = "welcome"
        self._suggest_state = None  # (tab, start_index)
        # workspace widget refs (built in show_workspace)
        self.tab_bar = None
        self.editor_holder = None
        self.mode_button = None
        self.suggest_bar = None
        self.suggest_row = None
        self.find_bar = None
        self.find_field = None
        self.replace_field = None
        self.match_text = None
        self.output_panel = None
        self.output_text = None
        self.explorer_overlay = None
        self.files_list = None

    # ------------------------------------------------------------------
    # small helpers
    # ------------------------------------------------------------------
    def snack(self, msg: str):
        self.page.show_dialog(ft.SnackBar(content=ft.Text(msg)))

    def apply_theme(self):
        self.page.theme_mode = (
            ft.ThemeMode.DARK if self.settings.theme == "dark" else ft.ThemeMode.LIGHT
        )

    def start(self):
        self.page.title = APP_TITLE
        self.apply_theme()
        self.show_welcome()

    def _editor_state_changed(self):
        if self.project is not None and self.tab_bar is not None:
            self.refresh_tabs()
            self.refresh_editor_area()

    def insert_into_editor(self, text: str) -> bool:
        tab = self.editor.active
        if tab is None:
            self.snack("Open a file in the editor first.")
            return False
        tab.insert_at_cursor(text)
        self._editor_state_changed()
        self.page.update()
        return True

    # ------------------------------------------------------------------
    # WELCOME VIEW
    # ------------------------------------------------------------------
    def show_welcome(self):
        self.project = None
        recent = self.storage.get_recent()
        recent_controls = []
        if recent:
            for name in recent:
                recent_controls.append(
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.FOLDER),
                        title=ft.Text(name),
                        subtitle=ft.Text("Recent project"),
                        on_click=lambda e, n=name: self.open_project(n),
                    )
                )
        else:
            recent_controls.append(
                ft.Text("No recent projects yet.", color=ft.Colors.OUTLINE)
            )

        template_controls = []
        for key, tpl in PROJECT_TEMPLATES.items():
            template_controls.append(
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.DESCRIPTION),
                    title=ft.Text(tpl["title"]),
                    subtitle=ft.Text(tpl["description"]),
                    on_click=lambda e, k=key: self.new_project_dialog(preset=k),
                )
            )

        view = ft.Column(
            controls=[
                ft.Container(
                    padding=ft.Padding(top=28, bottom=8),
                    content=ft.Column(
                        controls=[
                            ft.Icon(ft.Icons.CODE, size=52, color=ft.Colors.GREEN_400),
                            ft.Text(
                                APP_TITLE,
                                size=30,
                                weight=ft.FontWeight.BOLD,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                "Mobile Python & Flet editor",
                                size=14,
                                color=ft.Colors.OUTLINE,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                    ),
                ),
                ft.Row(
                    controls=[
                        ft.FilledButton(
                            "New Project",
                            icon=ft.Icons.ADD,
                            on_click=lambda e: self.new_project_dialog(),
                        ),
                        ft.OutlinedButton(
                            "Open Project",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=lambda e: self.open_project_dialog(),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.MENU_BOOK,
                            tooltip="Flet API Browser",
                            on_click=lambda e: self.show_api_browser("welcome"),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.SETTINGS,
                            tooltip="Settings",
                            on_click=lambda e: self.settings_dialog(),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    wrap=True,
                ),
                ft.Text("Recent projects", size=16, weight=ft.FontWeight.BOLD),
                ft.Column(controls=recent_controls, spacing=0),
                ft.Text("Quick start from a template", size=16, weight=ft.FontWeight.BOLD),
                ft.Column(controls=template_controls, spacing=0),
                ft.Container(
                    padding=ft.Padding(top=10),
                    content=ft.Text(
                        f"Flet API data built in: {self.db.class_count} classes • "
                        f"{self.db.enum_count} enums (Flet {self.db.meta.get('flet_version', '1.1.4')})",
                        size=12,
                        color=ft.Colors.OUTLINE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
        )
        self.page.controls.clear()
        self.page.add(view)
        self.page.update()

    # ------------------------------------------------------------------
    # PROJECT DIALOGS
    # ------------------------------------------------------------------
    def new_project_dialog(self, preset: str = "hello"):
        name_field = ft.TextField(label="Project name", autofocus=True)
        template_dd = ft.Dropdown(
            label="Template",
            value=preset,
            options=[
                ft.DropdownOption(key=k, text=v["title"])
                for k, v in PROJECT_TEMPLATES.items()
            ],
        )
        error_text = ft.Text("", color=ft.Colors.RED_400)

        def create(e):
            name = (name_field.value or "").strip()
            tpl = PROJECT_TEMPLATES[template_dd.value]
            try:
                self.storage.create_project(name, tpl["files"])
            except StorageError as ex:
                error_text.value = str(ex)
                self.page.update()
                return
            self.page.pop_dialog()
            self.open_project(name)

        dlg = ft.AlertDialog(
            title=ft.Text("New Project"),
            content=ft.Column(
                controls=[name_field, template_dd, error_text],
                tight=True,
                width=320,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                ft.FilledButton("Create", on_click=create),
            ],
        )
        self.page.show_dialog(dlg)

    def open_project_dialog(self):
        projects = self.storage.list_projects()
        if not projects:
            self.snack("No projects yet — create one first.")
            return
        list_view = ft.ListView(spacing=0, height=320)

        def rebuild():
            list_view.controls.clear()
            for name in self.storage.list_projects():
                list_view.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.FOLDER),
                        title=ft.Text(name),
                        trailing=ft.IconButton(
                            icon=ft.Icons.DELETE,
                            tooltip="Delete project",
                            on_click=lambda e, n=name: confirm_delete_project(n),
                        ),
                        on_click=lambda e, n=name: pick(n),
                    )
                )

        def pick(name):
            self.page.pop_dialog()
            self.open_project(name)

        def confirm_delete_project(name):
            def do_delete(e):
                self.storage.delete_project(name)
                self.page.pop_dialog()  # close confirm
                rebuild()
                self.page.update()

            self.page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("Delete project?"),
                    content=ft.Text(
                        f"Delete the project '{name}' and all its files? "
                        "This cannot be undone."
                    ),
                    actions=[
                        ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                        ft.FilledButton("Delete", on_click=do_delete),
                    ],
                )
            )

        rebuild()
        dlg = ft.AlertDialog(
            title=ft.Text("Open Project"),
            content=ft.Container(content=list_view, width=320),
            actions=[ft.TextButton("Close", on_click=lambda e: self.page.pop_dialog())],
        )
        self.page.show_dialog(dlg)

    def open_project(self, name: str):
        self.editor.close_all()
        self.project = name
        self.storage.touch_recent(name)
        self.show_workspace()
        files = [f for f in self.storage.list_files(name) if f.endswith(".py")]
        if "main.py" in files:
            self.editor.open_file(name, "main.py")
        elif files:
            self.editor.open_file(name, files[0])
        self.refresh_tabs()
        self.refresh_editor_area()
        self.refresh_files()

    def close_project(self):
        self.editor.close_all()
        self.show_welcome()

    # ------------------------------------------------------------------
    # WORKSPACE VIEW
    # ------------------------------------------------------------------
    def show_workspace(self):
        name = self.project or ""
        self.tab_bar = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=4)
        self.suggest_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=4)
        self.suggest_bar = ft.Container(
            content=self.suggest_row,
            visible=False,
            padding=ft.Padding(left=6, right=6, top=2, bottom=2),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        )
        self.find_field = ft.TextField(
            label="Find", expand=True, text_size=13,
            on_submit=lambda e: self.find_next(),
        )
        self.replace_field = ft.TextField(label="Replace", expand=True, text_size=13)
        self.match_text = ft.Text("", size=12)
        self.find_bar = ft.Container(
            visible=False,
            padding=ft.Padding(left=6, right=6, top=4, bottom=4),
            content=ft.Row(
                controls=[
                    self.find_field,
                    self.replace_field,
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_DOWN,
                        tooltip="Find next",
                        on_click=lambda e: self.find_next(),
                    ),
                    ft.TextButton("Replace", on_click=lambda e: self.replace_one()),
                    ft.TextButton("All", on_click=lambda e: self.replace_all()),
                    self.match_text,
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        tooltip="Close find bar",
                        on_click=lambda e: self.toggle_find(False),
                    ),
                ],
                wrap=True,
            ),
        )
        self.editor_holder = ft.Container(
            expand=True,
            padding=8,
            content=ft.Text(
                "Open a file from the Files panel.", color=ft.Colors.OUTLINE
            ),
        )
        self.mode_button = ft.IconButton(
            icon=ft.Icons.HIGHLIGHT,
            tooltip="Colored view (read-only)",
            on_click=lambda e: self.toggle_highlight(),
        )
        self.output_text = ft.Text(
            "",
            font_family="monospace",
            size=12,
            selectable=True,
            no_wrap=not self.settings.word_wrap,
        )
        self.output_panel = ft.Container(
            visible=False,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Output", weight=ft.FontWeight.BOLD, expand=True),
                            ft.IconButton(
                                icon=ft.Icons.CLEAR_ALL,
                                tooltip="Clear output",
                                on_click=lambda e: self.set_output(""),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                tooltip="Hide output",
                                on_click=lambda e: self.toggle_output(False),
                            ),
                        ]
                    ),
                    ft.Container(
                        height=140,
                        content=ft.Column(
                            controls=[self.output_text], scroll=ft.ScrollMode.AUTO
                        ),
                    ),
                ],
                spacing=0,
            ),
        )
        self.files_list = ft.ListView(expand=True, spacing=0)
        explorer = ft.Container(
            width=280,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Files", weight=ft.FontWeight.BOLD, expand=True),
                            ft.IconButton(
                                icon=ft.Icons.ADD,
                                tooltip="New file",
                                on_click=lambda e: self.new_file_dialog(),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                tooltip="Close files panel",
                                on_click=lambda e: self.toggle_explorer(False),
                            ),
                        ]
                    ),
                    self.files_list,
                ],
                spacing=0,
            ),
        )
        scrim = ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.45, ft.Colors.BLACK),
            on_click=lambda e: self.toggle_explorer(False),
        )
        self.explorer_overlay = ft.Row(
            controls=[explorer, scrim], visible=False, expand=True, spacing=0
        )

        top_bar = ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            padding=ft.Padding(left=2, right=2, top=2, bottom=2),
            content=ft.Row(
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        tooltip="Back to projects",
                        on_click=lambda e: self.close_project(),
                    ),
                    ft.Text(name, size=17, weight=ft.FontWeight.BOLD, expand=True),
                    ft.IconButton(
                        icon=ft.Icons.FOLDER_OPEN,
                        tooltip="Files",
                        on_click=lambda e: self.toggle_explorer(True),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.PLAY_ARROW,
                        tooltip="Run current file",
                        on_click=lambda e: self.run_current(),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CHECK_CIRCLE,
                        tooltip="Check syntax",
                        on_click=lambda e: self.check_current(),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.SAVE,
                        tooltip="Save file",
                        on_click=lambda e: self.save_current(),
                    ),
                    self.mode_button,
                    ft.IconButton(
                        icon=ft.Icons.SEARCH,
                        tooltip="Find & replace",
                        on_click=lambda e: self.toggle_find(),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.MORE_VERT,
                        tooltip="Menu",
                        on_click=lambda e: self.workspace_menu(),
                    ),
                ],
                spacing=0,
            ),
        )

        body = ft.Column(
            controls=[
                top_bar,
                ft.Container(
                    content=self.tab_bar,
                    padding=ft.Padding(left=4, right=4, top=2, bottom=2),
                ),
                self.suggest_bar,
                self.find_bar,
                self.editor_holder,
                self.output_panel,
            ],
            expand=True,
            spacing=0,
        )
        root = ft.Stack(controls=[body, self.explorer_overlay], expand=True)
        self.page.controls.clear()
        self.page.add(root)
        self.page.update()

    # -- workspace refresh helpers --------------------------------------
    def refresh_tabs(self):
        if self.tab_bar is None:
            return
        chips = []
        for tab in self.editor.tabs:
            label = tab.name + (" •" if tab.dirty else "")
            is_active = tab is self.editor.active
            chips.append(
                ft.Container(
                    bgcolor=(
                        ft.Colors.SURFACE_CONTAINER_HIGHEST
                        if is_active
                        else ft.Colors.SURFACE_CONTAINER
                    ),
                    border_radius=8,
                    padding=ft.Padding(left=6, right=6, top=2, bottom=2),
                    content=ft.Row(
                        controls=[
                            ft.GestureDetector(
                                content=ft.Text(label, size=13),
                                on_tap=lambda e, t=tab: self.editor.switch_to(t),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_size=14,
                                tooltip="Close tab",
                                on_click=lambda e, t=tab: self.close_tab(t),
                            ),
                        ],
                        spacing=0,
                        tight=True,
                    ),
                )
            )
        self.tab_bar.controls = chips

    def toggle_highlight(self):
        tab = self.editor.active
        if tab is None:
            self.snack("Open a file first.")
            return
        self.editor.toggle_mode(tab)
        self.page.update()

    def refresh_editor_area(self):
        if self.editor_holder is None:
            return
        tab = self.editor.active
        if tab is None:
            self.editor_holder.content = ft.Text(
                "Open a file from the Files panel.", color=ft.Colors.OUTLINE
            )
        elif tab.mode == "highlight":
            self.editor_holder.content = tab.highlight_view(
                dark=self.settings.theme == "dark",
                word_wrap=self.settings.word_wrap,
            )
        else:
            self.editor_holder.content = tab.field
        if self.mode_button is not None:
            if tab is not None and tab.mode == "highlight":
                self.mode_button.icon = ft.Icons.EDIT
                self.mode_button.tooltip = "Back to editing"
            else:
                self.mode_button.icon = ft.Icons.HIGHLIGHT
                self.mode_button.tooltip = "Colored view (read-only)"
        self.hide_suggestions()

    def refresh_files(self):
        if self.files_list is None or self.project is None:
            return
        tiles = []
        for rel in self.storage.list_files(self.project):
            tiles.append(
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.INSERT_DRIVE_FILE),
                    title=ft.Text(rel, size=13),
                    trailing=ft.IconButton(
                        icon=ft.Icons.MORE_VERT,
                        tooltip="File actions",
                        on_click=lambda e, r=rel: self.file_actions_dialog(r),
                    ),
                    on_click=lambda e, r=rel: self.open_file_from_explorer(r),
                )
            )
        if not tiles:
            tiles.append(ft.Text("No files yet. Tap + to create one."))
        self.files_list.controls = tiles

    def open_file_from_explorer(self, rel: str):
        self.editor.open_file(self.project, rel)
        self.toggle_explorer(False)

    # -- panels ------------------------------------------------------------
    def toggle_explorer(self, show: bool):
        if self.explorer_overlay is not None:
            self.explorer_overlay.visible = show
            if show:
                self.refresh_files()
            self.page.update()

    def toggle_output(self, show: bool):
        if self.output_panel is not None:
            self.output_panel.visible = show
            self.page.update()

    def set_output(self, text: str):
        if self.output_text is not None:
            self.output_text.value = text
            self.output_panel.visible = True
            self.page.update()

    def toggle_find(self, show: bool | None = None):
        if self.find_bar is not None:
            self.find_bar.visible = (
                not self.find_bar.visible if show is None else show
            )
            self.page.update()

    # -- tab actions ----------------------------------------------------------
    def close_tab(self, tab):
        result = self.editor.close_tab(tab)
        if result == "needs_confirm":
            def do_close(e):
                self.page.pop_dialog()
                self.editor.close_tab(tab, force=True)

            self.page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("Unsaved changes"),
                    content=ft.Text(
                        f"'{tab.name}' has unsaved changes. "
                        "Save them before closing?"
                    ),
                    actions=[
                        ft.TextButton(
                            "Cancel", on_click=lambda e: self.page.pop_dialog()
                        ),
                        ft.TextButton(
                            "Discard",
                            on_click=lambda e: (
                                self.page.pop_dialog(),
                                self.editor.close_tab(tab, force=True),
                            ),
                        ),
                        ft.FilledButton(
                            "Save & Close",
                            on_click=lambda e: (
                                self.page.pop_dialog(),
                                self.editor.save_tab(tab),
                                self.editor.close_tab(tab, force=True),
                            ),
                        ),
                    ],
                )
            )

    def save_current(self):
        tab = self.editor.active
        if tab is None:
            self.snack("No file is open.")
            return
        self.editor.save_tab(tab)
        self.snack(f"Saved {tab.relpath}")

    # -- run / check ------------------------------------------------------------
    def run_current(self):
        tab = self.editor.active
        if tab is None:
            self.snack("Open a file first.")
            return
        if tab.dirty:
            self.editor.save_tab(tab)
        src = tab.content
        result = runner.run_python(src, filename=tab.relpath)
        if result.status == "flet":
            ok, line, msg = runner.syntax_check(src, filename=tab.relpath)
            check_line = (
                "Syntax check: OK — no errors."
                if ok
                else f"Syntax check: line {line}: {msg}"
            )
            self.set_output(f"▶ {tab.relpath}\n\n{result.error}\n\n{check_line}")
        elif result.status == "timeout":
            self.set_output(
                f"▶ {tab.relpath}\n\n⏱ Still running after 10 seconds — "
                "stopped waiting (the script may contain an infinite loop).\n\n"
                f"Output so far:\n{result.output}"
            )
        elif result.status == "error":
            self.set_output(
                f"▶ {tab.relpath}\n\n{result.output}\n{result.error}".rstrip()
            )
        else:
            out = result.output if result.output else "(no output)"
            self.set_output(f"▶ {tab.relpath}\n\n{out}\n\n✔ Finished OK.")

    def check_current(self):
        tab = self.editor.active
        if tab is None:
            self.snack("Open a file first.")
            return
        ok, line, msg = runner.syntax_check(tab.content, filename=tab.relpath)
        if ok:
            self.set_output(f"✔ {tab.relpath}: no syntax errors.")
        else:
            self.set_output(f"✘ {tab.relpath}: {msg}")
            if line:
                tab.goto_line(line)

    # -- find & replace ---------------------------------------------------------
    def _update_match_count(self, total: int):
        if self.match_text is not None:
            self.match_text.value = f"{total} match(es)" if total else "no matches"
            self.page.update()

    def find_next(self):
        tab = self.editor.active
        if tab is None:
            return
        term = self.find_field.value or ""
        found, total = self.editor.find_next(tab, term)
        self._update_match_count(total)
        if not found:
            self.snack("Not found.")
        self.page.update()

    def replace_one(self):
        tab = self.editor.active
        if tab is None:
            return
        term = self.find_field.value or ""
        repl = self.replace_field.value or ""
        _replaced, total = self.editor.replace_selection_or_next(tab, term, repl)
        self._update_match_count(self.editor.find_count(tab, term))
        self._editor_state_changed()
        self.page.update()

    def replace_all(self):
        tab = self.editor.active
        if tab is None:
            return
        term = self.find_field.value or ""
        repl = self.replace_field.value or ""
        count = self.editor.replace_all(tab, term, repl)
        self._update_match_count(0)
        self.snack(f"Replaced {count} occurrence(s).")
        self._editor_state_changed()
        self.page.update()

    # -- quick-complete strip ------------------------------------------------------
    def hide_suggestions(self):
        if self.suggest_bar is not None:
            self.suggest_bar.visible = False
            self._suggest_state = None

    def _text_changed(self, tab):
        if tab is not self.editor.active or self.suggest_bar is None:
            return
        hit = completion.ft_prefix_at(tab.content, tab.cursor_offset())
        if not hit:
            self.hide_suggestions()
            self.page.update()
            return
        prefix, start = hit
        suggestions = self.db.suggest(prefix)
        if not suggestions:
            self.hide_suggestions()
            self.page.update()
            return
        self._suggest_state = (tab, start)
        self.suggest_row.controls = [
            ft.TextButton(
                f"ft.{name}",
                on_click=lambda e, n=name: self._apply_suggestion(n),
            )
            for name in suggestions
        ]
        self.suggest_bar.visible = True
        self.page.update()

    def _apply_suggestion(self, name: str):
        if not self._suggest_state:
            return
        tab, start = self._suggest_state
        text = tab.content
        cur = tab.cursor_offset()
        tab.field.value = text[:start] + f"ft.{name}" + text[cur:]
        tab.set_cursor(start + len("ft.") + len(name))
        self.hide_suggestions()
        self._editor_state_changed()
        self.page.update()

    # -- files ---------------------------------------------------------------------
    def new_file_dialog(self):
        name_field = ft.TextField(
            label="File name (e.g. helpers.py or ui/home.py)",
            value="new_file.py",
            autofocus=True,
        )
        template_dd = ft.Dropdown(
            label="Template",
            value="empty",
            options=[
                ft.DropdownOption(key=k, text=v["title"])
                for k, v in FILE_TEMPLATES.items()
            ],
        )
        error_text = ft.Text("", color=ft.Colors.RED_400)

        def create(e):
            rel = (name_field.value or "").strip()
            content = FILE_TEMPLATES[template_dd.value]["content"]
            try:
                self.storage.create_file(self.project, rel, content)
            except StorageError as ex:
                error_text.value = str(ex)
                self.page.update()
                return
            self.page.pop_dialog()
            self.refresh_files()
            self.editor.open_file(self.project, rel)
            self.toggle_explorer(False)

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("New File"),
                content=ft.Column(
                    controls=[name_field, template_dd, error_text],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                    ft.FilledButton("Create", on_click=create),
                ],
            )
        )

    def file_actions_dialog(self, rel: str):
        def do_rename(e):
            self.page.pop_dialog()
            self.rename_file_dialog(rel)

        def do_delete(e):
            self.page.pop_dialog()
            self.delete_file_dialog(rel)

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(rel),
                content=ft.Column(
                    controls=[
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.EDIT),
                            title=ft.Text("Rename"),
                            on_click=do_rename,
                        ),
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.DELETE),
                            title=ft.Text("Delete"),
                            on_click=do_delete,
                        ),
                    ],
                    tight=True,
                    width=280,
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda e: self.page.pop_dialog())
                ],
            )
        )

    def rename_file_dialog(self, rel: str):
        name_field = ft.TextField(label="New name", value=rel, autofocus=True)
        error_text = ft.Text("", color=ft.Colors.RED_400)

        def do_rename(e):
            new_rel = (name_field.value or "").strip()
            open_tab = next(
                (t for t in self.editor.tabs if t.relpath == rel), None
            )
            try:
                if open_tab is not None:
                    if open_tab.dirty:
                        self.editor.save_tab(open_tab)
                    self.editor.close_tab(open_tab, force=True)
                self.storage.rename_file(self.project, rel, new_rel)
            except StorageError as ex:
                error_text.value = str(ex)
                self.page.update()
                return
            self.page.pop_dialog()
            self.refresh_files()
            if open_tab is not None:
                self.editor.open_file(self.project, new_rel)
            self.page.update()

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Rename file"),
                content=ft.Column(
                    controls=[name_field, error_text], tight=True, width=320
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                    ft.FilledButton("Rename", on_click=do_rename),
                ],
            )
        )

    def delete_file_dialog(self, rel: str):
        def do_delete(e):
            open_tab = next(
                (t for t in self.editor.tabs if t.relpath == rel), None
            )
            if open_tab is not None:
                self.editor.close_tab(open_tab, force=True)
            self.storage.delete_file(self.project, rel)
            self.page.pop_dialog()
            self.refresh_files()
            self.page.update()

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Delete file?"),
                content=ft.Text(f"Delete '{rel}' permanently?"),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                    ft.FilledButton("Delete", on_click=do_delete),
                ],
            )
        )

    # -- workspace menu --------------------------------------------------------------
    def workspace_menu(self):
        def item(icon, label, handler):
            def on_click(e):
                self.page.pop_dialog()
                handler()

            return ft.ListTile(
                leading=ft.Icon(icon), title=ft.Text(label), on_click=on_click
            )

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Menu"),
                content=ft.Column(
                    controls=[
                        item(ft.Icons.SAVE, "Save all files", self._menu_save_all),
                        item(ft.Icons.SEARCH, "Go to line…", self.goto_line_dialog),
                        item(
                            ft.Icons.MENU_BOOK,
                            "Flet API Browser",
                            lambda: self.show_api_browser("workspace"),
                        ),
                        item(ft.Icons.SETTINGS, "Settings", self.settings_dialog),
                        item(ft.Icons.HOME, "Close project", self.close_project),
                    ],
                    tight=True,
                    width=280,
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda e: self.page.pop_dialog())
                ],
            )
        )

    def _menu_save_all(self):
        count = self.editor.save_all()
        self.snack(f"Saved {count} file(s)." if count else "Nothing to save.")

    def goto_line_dialog(self):
        tab = self.editor.active
        if tab is None:
            self.snack("Open a file first.")
            return
        line_field = ft.TextField(
            label="Line number", keyboard_type=ft.KeyboardType.NUMBER, autofocus=True
        )

        def go(e):
            raw = (line_field.value or "").strip()
            if not raw.isdigit():
                self.snack("Enter a line number.")
                return
            self.page.pop_dialog()
            if not tab.goto_line(int(raw)):
                self.snack("Line number is out of range.")
            self.page.update()

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Go to Line"),
                content=line_field,
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                    ft.FilledButton("Go", on_click=go),
                ],
            )
        )

    # ------------------------------------------------------------------
    # SETTINGS DIALOG
    # ------------------------------------------------------------------
    def settings_dialog(self):
        theme_group = ft.RadioGroup(
            content=ft.Row(
                controls=[
                    ft.Radio(value="dark", label="Dark"),
                    ft.Radio(value="light", label="Light"),
                ]
            ),
            value=self.settings.theme,
        )
        font_label = ft.Text(f"Editor font size: {self.settings.font_size}")
        font_slider = ft.Slider(
            min=12,
            max=24,
            divisions=12,
            value=self.settings.font_size,
            label="{value}",
            on_change=lambda e: setattr(
                font_label, "value", f"Editor font size: {int(e.control.value)}"
            )
            or self.page.update(),
        )
        wrap_switch = ft.Switch(label="Word wrap (output & docs)", value=self.settings.word_wrap)
        autosave_switch = ft.Switch(label="Autosave on switch / blur", value=self.settings.autosave)

        def apply(e):
            self.settings.theme = theme_group.value
            self.settings.font_size = int(font_slider.value)
            self.settings.word_wrap = wrap_switch.value
            self.settings.autosave = autosave_switch.value
            self.settings.save()
            self.apply_theme()
            self.editor.apply_font_size(self.settings.font_size)
            if self.output_text is not None:
                self.output_text.no_wrap = not self.settings.word_wrap
            self.page.pop_dialog()
            self.snack("Settings saved.")
            self.page.update()

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Settings"),
                content=ft.Column(
                    controls=[
                        ft.Text("Theme", weight=ft.FontWeight.BOLD),
                        theme_group,
                        font_label,
                        font_slider,
                        wrap_switch,
                        autosave_switch,
                    ],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: self.page.pop_dialog()),
                    ft.FilledButton("Apply", on_click=apply),
                ],
            )
        )

    # ------------------------------------------------------------------
    # API BROWSER VIEW
    # ------------------------------------------------------------------
    def show_api_browser(self, return_to: str):
        self._api_return = return_to
        search = ft.TextField(
            label="Search Flet classes (e.g. Text, Row, Slider…)",
            prefix_icon=ft.Icons.SEARCH,
            on_change=lambda e: refresh_list(e.control.value or ""),
        )
        list_view = ft.ListView(expand=True, spacing=0)

        def refresh_list(query: str):
            names = self.db.search_classes(query)
            list_view.controls = [
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.CODE),
                    title=ft.Text(name),
                    subtitle=ft.Text(
                        (self.db.get_class(name) or {}).get("doc", "")[:70]
                    ),
                    on_click=lambda e, n=name: self.class_detail_dialog(n),
                )
                for name in names
            ]
            self.page.update()

        refresh_list("")
        view = ft.Column(
            controls=[
                ft.Container(
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    padding=ft.Padding(left=2, right=2, top=2, bottom=2),
                    content=ft.Row(
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK,
                                tooltip="Back",
                                on_click=lambda e: self._leave_api_browser(),
                            ),
                            ft.Text(
                                f"Flet API Browser — {self.db.class_count} classes",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                expand=True,
                            ),
                        ]
                    ),
                ),
                ft.Container(content=search, padding=8),
                list_view,
            ],
            expand=True,
            spacing=0,
        )
        self.page.controls.clear()
        self.page.add(view)
        self.page.update()

    def _leave_api_browser(self):
        if self._api_return == "workspace" and self.project is not None:
            self.show_workspace()
            self.refresh_tabs()
            self.refresh_editor_area()
            self.refresh_files()
        else:
            self.show_welcome()

    def class_detail_dialog(self, name: str):
        info = self.db.get_class(name)
        if info is None:
            return
        rows = [
            ft.Text(name, size=20, weight=ft.FontWeight.BOLD),
            ft.Text(info.get("module", ""), size=12, color=ft.Colors.OUTLINE),
        ]
        if info.get("doc"):
            rows.append(ft.Text(info["doc"], size=13))
        rows.append(
            ft.FilledButton(
                f"Insert  {info['snippet']}",
                icon=ft.Icons.ADD,
                on_click=lambda e: self._insert_and_close(info["snippet"]),
            )
        )
        props = info.get("properties", [])
        if props:
            rows.append(
                ft.Text(
                    f"Properties ({len(props)})",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                )
            )
            for p in props:
                rows.append(
                    ft.Text(
                        f"{p['name']}: {p['type']}"
                        + (f"  = {p['default']}" if p["default"] else ""),
                        font_family="monospace",
                        size=12,
                    )
                )
                for enum_name in self.db.enums_in_type(p["type"]):
                    values = self.db.enum_values(enum_name)
                    if values:
                        shown = ", ".join(values[:14])
                        if len(values) > 14:
                            shown += f", … (+{len(values) - 14} more)"
                        rows.append(
                            ft.Text(
                                f"{enum_name}: {shown}",
                                size=11,
                                color=ft.Colors.GREEN_400,
                            )
                        )
                        rows.append(
                            ft.TextButton(
                                f"Insert  {p['name']}=ft.{enum_name}.",
                                on_click=lambda e, pn=p["name"], en=enum_name: (
                                    self._insert_and_close(f"{pn}=ft.{en}.")
                                ),
                            )
                        )
                rows.append(
                    ft.TextButton(
                        f"Insert  {p['name']}=",
                        on_click=lambda e, pn=p["name"]: self._insert_and_close(
                            f"{pn}="
                        ),
                    )
                )
        methods = info.get("methods", [])
        if methods:
            rows.append(
                ft.Text(
                    f"Methods ({len(methods)})",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                )
            )
            for m in methods:
                rows.append(
                    ft.Text(
                        f"{m['name']}{m['sig']}",
                        font_family="monospace",
                        size=12,
                    )
                )
        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(f"ft.{name}"),
                content=ft.Container(
                    content=ft.Column(
                        controls=rows, scroll=ft.ScrollMode.AUTO, spacing=4
                    ),
                    width=340,
                    height=430,
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda e: self.page.pop_dialog())
                ],
            )
        )

    def _insert_and_close(self, text: str):
        if self.insert_into_editor(text):
            self.page.pop_dialog()
            if self._api_return == "workspace":
                self._leave_api_browser()
            self.snack("Inserted.")


def main(page: ft.Page):
    IDEApp(page).start()


if __name__ == "__main__" and os.environ.get("CZIDE_NO_RUN") != "1":
    ft.run(main)
