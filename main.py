import flet as ft
import json
import os

card = {}

if os.path.exists("card.json"):
    try:
        with open("card.json", "r", encoding="utf-8") as file:
            card = json.load(file)
    except:
        card = {}

def main(page: ft.Page):
    page.window.height = 740
    page.window.width = 390
    page.theme_mode = ft.ThemeMode.DARK

    def word():
        my_cards = []
        for i in card:
            my_cards.append(
                ft.Card(
                    content=ft.Container(
                        width=380,
                        height=120,
                        bgcolor="#ff393939",
                        padding=15,
                        border_radius=12,
                        content=ft.Column(
                            spacing=10,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("English", color="grey", size=14),
                                        ft.Text(i, color="white", size=20, weight=ft.FontWeight.BOLD),
                                    ]
                                ),
                                ft.Divider(height=1, color="#ff555555"),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("بالعربي", color="grey", size=14),
                                        ft.Text(card[i], color="green", size=20, weight=ft.FontWeight.BOLD),
                                    ]
                                ),
                            ]
                        )
                    )
                )
            )
        if not my_cards:
            my_cards.append(ft.Text("No words yet, add one!", color="white", size=18))
        return my_cards

    def go_home(e):
        page.navigate("/home")

    def go_word(e):
        page.navigate("/word")

    def on_nav_change(e):
        if e.control.selected_index == 0:
            page.navigate("/word")
        else:
            page.navigate("/home")

    def open_simple_action(e):
        if eng.value and arb.value:
            card[eng.value] = arb.value
            page.show_dialog(
                ft.SnackBar(
                    content=ft.Text("The word has been added successfully"),
                    action="View",
                    on_action=go_word,
                )
            )
            eng.value = ""
            arb.value = ""
            page.update()
            with open("card.json", "w", encoding="utf-8") as file:
                json.dump(card, file, indent=4, ensure_ascii=False)
        else:
            page.show_dialog(
                ft.SnackBar(
                    content=ft.Text("Please fill in all the fields"),
                )
            )

    eng = ft.TextField(label="English", show_cursor=True, cursor_color="blue")
    arb = ft.TextField(label="الكلمة بالعربي", show_cursor=True, cursor_color="blue")

    def route_change(e):
        page.views.clear()
        if page.route == "/home":
            page.views.append(
                ft.View(spacing=20, horizontal_alignment=ft.CrossAxisAlignment.CENTER, vertical_alignment=ft.MainAxisAlignment.CENTER,
                    route="/home",
                    navigation_bar=ft.NavigationBar(on_change=on_nav_change, selected_index=1, destinations=[ft.NavigationBarDestination(icon=ft.Icons.PERSON, label="Word"), ft.NavigationBarDestination(icon=ft.Icons.HOME, label="Home")], bgcolor="#ff141414"),
                    appbar=ft.AppBar(bgcolor="#ff101010", title=ft.Text("Add word", color="white", size=20), center_title=True),
                    controls=[
                        eng, arb, ft.Button("Add", bgcolor="#ff62b51e", color="white", width=200, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=3)), on_click=open_simple_action),
                    ]
                )
            )
        elif page.route == "/word":
            page.views.append(
                ft.View(
                    route="/word",
                    scroll=ft.ScrollMode.AUTO,
                    navigation_bar=ft.NavigationBar(on_change=on_nav_change, selected_index=0, destinations=[ft.NavigationBarDestination(icon=ft.Icons.PERSON, label="Word"), ft.NavigationBarDestination(icon=ft.Icons.HOME, label="Home")], bgcolor="#ff141414"),
                    appbar=ft.AppBar(bgcolor="#ff101010", title=ft.Text("My words", color="white", size=20), center_title=True),
                    controls=word()
                )
            )
        page.update()

    def view_pop(e):
        page.views.pop()
        page.navigate(page.views[-1].route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    page.navigate("/home")

ft.run(main)