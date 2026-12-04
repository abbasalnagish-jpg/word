"""Project and file templates — all are real, working code."""

HELLO_MAIN = '''import flet as ft


def main(page: ft.Page):
    page.title = "Hello"
    page.padding = 24

    page.add(ft.Text("Hello from Code Zone IDE!", size=24))


ft.run(main)
'''

COUNTER_MAIN = '''import flet as ft


def main(page: ft.Page):
    page.title = "Counter"
    page.padding = 24
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    count = 0
    number = ft.Text("0", size=48, weight=ft.FontWeight.BOLD)

    def add_one(e):
        nonlocal count
        count = count + 1
        number.value = str(count)
        page.update()

    def minus_one(e):
        nonlocal count
        count = count - 1
        number.value = str(count)
        page.update()

    buttons = ft.Row(
        controls=[
            ft.FilledButton("Minus", on_click=minus_one),
            ft.FilledButton("Plus", on_click=add_one),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
    )

    page.add(number, buttons)


ft.run(main)
'''

TODO_MAIN = '''import json

import flet as ft

FILE_NAME = "tasks.json"


def load_data():
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_data(data):
    with open(FILE_NAME, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def main(page: ft.Page):
    page.title = "My Tasks"
    page.padding = 24

    data = load_data()

    task_field = ft.TextField(label="New task", expand=True)
    counter = ft.Text("Tasks: 0", size=16)
    tasks = ft.Column(spacing=8)

    def update_counter():
        counter.value = f"Tasks: {len(data)}"

    def make_row(item):
        check = ft.Checkbox(value=item["done"])

        def toggle(e):
            item["done"] = check.value
            save_data(data)

        check.on_change = toggle

        def delete(e):
            data.remove(item)
            tasks.controls.remove(row)
            save_data(data)
            update_counter()
            page.update()

        row = ft.Row(
            controls=[
                check,
                ft.Text(item["text"], size=18),
                ft.IconButton(ft.Icons.DELETE, on_click=delete),
            ]
        )
        return row

    def add_task(e):
        text_value = task_field.value.strip()
        if text_value == "":
            task_field.error_text = "Write the task first"
            page.update()
            return
        task_field.error_text = None
        item = {"text": text_value, "done": False}
        data.append(item)
        tasks.controls.append(make_row(item))
        task_field.value = ""
        save_data(data)
        update_counter()
        page.update()

    add_button = ft.FilledButton("Add", on_click=add_task)
    top_row = ft.Row(controls=[task_field, add_button])

    for item in data:
        tasks.controls.append(make_row(item))
    update_counter()

    page.add(top_row, counter, tasks)


ft.run(main)
'''

PLAIN_MAIN = '''"""A plain Python script."""


def main():
    print("Hello, world!")


if __name__ == "__main__":
    main()
'''

PROJECT_TEMPLATES = {
    "hello": {
        "title": "Flet App (Hello)",
        "description": "A minimal Flet app with one text label.",
        "files": {"main.py": HELLO_MAIN},
    },
    "counter": {
        "title": "Flet Counter",
        "description": "The interactive counter from the Code Zone course.",
        "files": {"main.py": COUNTER_MAIN},
    },
    "todo": {
        "title": "Flet To-Do (from the course)",
        "description": "Task list with add/delete and JSON saving.",
        "files": {"main.py": TODO_MAIN},
    },
    "blank": {
        "title": "Blank Python Project",
        "description": "An empty main.py to start from scratch.",
        "files": {"main.py": ""},
    },
}

FILE_TEMPLATES = {
    "empty": {"title": "Empty Python script", "content": ""},
    "main_guard": {"title": "Python script with main()", "content": PLAIN_MAIN},
    "flet_hello": {"title": "Flet App (Hello)", "content": HELLO_MAIN},
}
