import flet as ft
import json
import os

FILE_NAME = "card.json"


def load_words():
    """تحميل الكلمات من الملف، أو قاموس فارغ لو الملف غير موجود أو تالف."""
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r", encoding="utf-8") as file:
                data = json.load(file)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def save_words(words):
    """حفظ الكلمات في الملف."""
    with open(FILE_NAME, "w", encoding="utf-8") as file:
        json.dump(words, file, indent=4, ensure_ascii=False)


def main(page: ft.Page):
    # ---------- إعدادات الصفحة والثيم ----------
    page.title = "كلماتي"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.route = "/home"
    words = load_words()
    state = {"search": "", "editing": None}

    # ---------- عناصر شاشة الإضافة (تُبنى مرة وتُعاد تعبئتها) ----------
    eng_field = ft.TextField(
        label="الكلمة بالإنجليزية",
        hint_text="مثال: Book",
        autofocus=True,
        on_change=lambda e: refresh_add_button(),
    )
    arb_field = ft.TextField(
        label="معناها بالعربي",
        hint_text="مثال: كتاب",
        on_change=lambda e: refresh_add_button(),
    )
    error_text = ft.Text("", color=ft.Colors.ERROR, size=14)
    add_button = ft.FilledButton(
        "حفظ الكلمة",
        icon=ft.Icons.SAVE,
        height=52,
        disabled=True,
        on_click=lambda e: submit_word(),
    )

    def refresh_add_button():
        add_button.disabled = not (
            eng_field.value and eng_field.value.strip()
            and arb_field.value and arb_field.value.strip()
        )
        page.update()

    def show_message(text, action=None, on_action=None):
        page.show_dialog(
            ft.SnackBar(content=ft.Text(text), action=action, on_action=on_action)
        )

    # ---------- منطق الإضافة والتعديل ----------
    def submit_word():
        eng = eng_field.value.strip()
        arb = arb_field.value.strip()
        editing = state["editing"]
        if editing is None and eng in words:
            error_text.value = "الكلمة دي موجودة عندك قبل كده — جرّب كلمة جديدة."
            page.update()
            return
        if editing is not None and editing != eng:
            words.pop(editing, None)
        words[eng] = arb
        save_words(words)
        state["editing"] = None
        show_message("تم حفظ الكلمة بنجاح")
        page.navigate("/home")

    def start_add():
        state["editing"] = None
        eng_field.value = ""
        arb_field.value = ""
        error_text.value = ""
        refresh_add_button()
        page.navigate("/add")

    def start_edit(word):
        state["editing"] = word
        eng_field.value = word
        arb_field.value = words[word]
        error_text.value = ""
        refresh_add_button()
        page.navigate("/add")

    # ---------- منطق الحذف مع التراجع ----------
    def delete_word(word):
        removed = words.pop(word)
        save_words(words)
        build_route()

        def undo(e):
            words[word] = removed
            save_words(words)
            build_route()

        show_message(f"تم حذف كلمة {word}", action="تراجع", on_action=undo)

    def ask_delete(word):
        def confirm(e):
            page.pop_dialog()
            delete_word(word)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("حذف الكلمة؟"),
                content=ft.Text(f"هل أنت متأكد أنك تريد حذف كلمة {word}؟ يمكنك التراجع بعد الحذف مباشرة."),
                actions=[
                    ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton("حذف", on_click=confirm),
                ],
            )
        )

    # ---------- بناء بطاقة كلمة ----------
    def word_card(word):
        return ft.Card(
            content=ft.Container(
                padding=16,
                on_click=lambda e, w=word: start_edit(w),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=4,
                            expand=True,
                            controls=[
                                ft.Text(word, size=20, weight=ft.FontWeight.BOLD),
                                ft.Text(words[word], size=18, color=ft.Colors.GREEN_700),
                            ],
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_size=24,
                            tooltip="حذف الكلمة",
                            on_click=lambda e, w=word: ask_delete(w),
                        ),
                    ],
                ),
            )
        )

    # ---------- حالات الفراغ ----------
    def empty_state_no_words():
        return ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    ft.Icon(ft.Icons.MENU_BOOK, size=72, color=ft.Colors.GREEN),
                    ft.Text("لا توجد كلمات بعد", size=20, weight=ft.FontWeight.BOLD),
                    ft.Text("ابدأ رحلتك وأضف أول كلمة تتعلمها اليوم.", size=16, text_align=ft.TextAlign.CENTER),
                    ft.FilledButton("أضف أول كلمة", icon=ft.Icons.ADD, height=52, on_click=lambda e: start_add()),
                ],
            ),
        )

    def empty_state_no_results():
        return ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    ft.Icon(ft.Icons.SEARCH_OFF, size=72, color=ft.Colors.GREY),
                    ft.Text("لا توجد نتائج مطابقة", size=20, weight=ft.FontWeight.BOLD),
                    ft.Text("جرّب كلمة بحث مختلفة.", size=16),
                    ft.OutlinedButton("مسح البحث", height=48, on_click=lambda e: clear_search()),
                ],
            ),
        )

    def clear_search():
        state["search"] = ""
        build_route()

    # ---------- شريط التنقل ----------
    def nav_bar(selected):
        def changed(e):
            if e.control.selected_index == 0:
                if page.route != "/home":
                    page.navigate("/home")
            else:
                start_add()

        return ft.NavigationBar(
            selected_index=selected,
            on_change=changed,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="كلماتي"),
                ft.NavigationBarDestination(icon=ft.Icons.ADD_CIRCLE_OUTLINE, selected_icon=ft.Icons.ADD_CIRCLE, label="إضافة"),
            ],
        )

    # ---------- بناء الشاشات ----------
    def home_view():
        query = state["search"].strip().lower()
        visible = [
            w for w in words
            if query in w.lower() or query in words[w].lower()
        ]

        search_field = ft.TextField(
            hint_text="ابحث عن كلمة...",
            prefix_icon=ft.Icons.SEARCH,
            value=state["search"],
            on_change=lambda e: on_search(e.control.value),
        )

        if not words:
            body = empty_state_no_words()
        elif not visible:
            body = empty_state_no_results()
        else:
            body = ft.ListView(
                expand=True,
                spacing=12,
                controls=[word_card(w) for w in visible],
            )

        return ft.View(
            route="/home",
            appbar=ft.AppBar(
                title=ft.Text("كلماتي"),
                center_title=True,
                actions=[
                    ft.Container(
                        padding=ft.Padding.only(right=16),
                        content=ft.Text(f"{len(words)} كلمة", size=14),
                    )
                ],
            ),
            navigation_bar=nav_bar(0),
            floating_action_button=ft.FloatingActionButton(
                icon=ft.Icons.ADD,
                tooltip="إضافة كلمة جديدة",
                on_click=lambda e: start_add(),
            ),
            controls=[
                ft.Container(
                    padding=ft.Padding.only(left=16, right=16, top=16),
                    content=search_field,
                ),
                ft.Container(
                    expand=True,
                    padding=16,
                    content=body,
                ),
            ],
        )

    def on_search(value):
        state["search"] = value
        build_route()

    def add_view():
        editing = state["editing"]
        return ft.View(
            route="/add",
            appbar=ft.AppBar(
                title=ft.Text("تعديل كلمة" if editing else "إضافة كلمة جديدة"),
                center_title=True,
            ),
            navigation_bar=nav_bar(1),
            controls=[
                ft.Container(
                    padding=24,
                    content=ft.Column(
                        spacing=16,
                        controls=[
                            ft.Text(
                                "اكتب الكلمة ومعناها، ثم اضغط حفظ.",
                                size=16,
                            ),
                            eng_field,
                            arb_field,
                            error_text,
                            add_button,
                        ],
                    ),
                )
            ],
        )

    def build_route():
        page.views.clear()
        if page.route == "/add":
            page.views.append(add_view())
        else:
            page.views.append(home_view())
        page.update()

    def view_pop(e):
        page.views.pop()
        page.navigate(page.views[-1].route)

    page.on_route_change = build_route
    page.on_view_pop = view_pop
    page.navigate("/home")


ft.run(main)
 