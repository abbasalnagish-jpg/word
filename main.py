import json

import flet as ft
from flet_audio import Audio
import edge_tts

# الأصوات المتاحة: (المفتاح، الاسم المعروض)
VOICES = [
    ("en-US-ChristopherNeural", "Christopher — Deep American (default)"),
    ("en-US-EricNeural", "Eric — American Male"),
    ("en-US-GuyNeural", "Guy — American Male"),
    ("en-US-AriaNeural", "Aria — American Female"),
    ("ar-EG-ShakirNeural", "Shakir — Egyptian Arabic Male"),
    ("ar-SA-HamedNeural", "Hamed — Arabic Male"),
    ("ar-EG-SalmaNeural", "Salma — Egyptian Arabic Female"),
]

HISTORY_FILE = "history.json"
HISTORY_LIMIT = 10


async def text_to_speech(text, voice, rate, pitch):
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=f"{rate:+d}%",
        pitch=f"{pitch:+d}Hz",
    )
    data = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            data += chunk["data"]
    return data


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            items = json.load(f)
        return items if isinstance(items, list) else []
    except Exception:
        return []


def save_history(items):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False)
    except Exception:
        pass


def main(page: ft.Page):
    page.title = "abbas"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_200)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_200)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.padding = 24
    page.scroll = ft.ScrollMode.AUTO
    page.appbar = ft.AppBar(
        title=ft.Text("Convert text to voice speech",
                      weight=ft.FontWeight.BOLD),
        elevation=5,
    )

    # مشغّل صوت واحد ثابت: يبقى محفوظاً طوال عمل التطبيق
    # حتى لا يتوقف الصوت بعد انتهاء الضغطة
    audio = Audio()
    page.overlay.append(audio)

    status = ft.Text("")
    counter = ft.Text("", size=12)

    def update_counter():
        text = field_word.value or ""
        words = len(text.split())
        counter.value = f"{words} words — {len(text)} characters"

    def on_text_change(e):
        update_counter()
        page.update()

    field_word = ft.TextField(
        value="hello word!",
        hint_text="Enter the text you want to convert to voice speech.....",
        multiline=True,
        min_lines=6,
        max_lines=10,
        expand=True,
        text_style=ft.TextStyle(15, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLUE_200),
        on_change=on_text_change,
    )

    voice_dropdown = ft.Dropdown(
        label="Voice",
        value=VOICES[0][0],
        options=[ft.dropdown.Option(key, label) for key, label in VOICES],
        expand=True,
    )

    rate_label = ft.Text("Speed: -10%")
    pitch_label = ft.Text("Pitch (depth): -15Hz")

    def on_rate_change(e):
        rate_label.value = f"Speed: {int(rate_slider.value):+d}%"
        page.update()

    def on_pitch_change(e):
        pitch_label.value = f"Pitch (depth): {int(pitch_slider.value):+d}Hz"
        page.update()

    rate_slider = ft.Slider(
        min=-50, max=50, value=-10, divisions=20,
        label="{value}%", on_change=on_rate_change, expand=True,
    )
    pitch_slider = ft.Slider(
        min=-30, max=30, value=-15, divisions=12,
        label="{value}Hz", on_change=on_pitch_change, expand=True,
    )

    history = load_history()
    history_column = ft.Column(spacing=2)

    def refresh_history():
        history_column.controls = []
        if history:
            history_column.controls.append(
                ft.Text("Recent texts:", weight=ft.FontWeight.BOLD))
        for item in history:
            history_column.controls.append(
                ft.TextButton(
                    text=item if len(item) <= 60 else item[:60] + "...",
                    on_click=lambda e, t=item: load_from_history(t),
                )
            )

    def load_from_history(text):
        field_word.value = text
        update_counter()
        page.update()

    def remember(text):
        if text in history:
            history.remove(text)
        history.insert(0, text)
        del history[HISTORY_LIMIT:]
        save_history(history)
        refresh_history()

    async def speek(e):
        word = field_word.value.strip() if field_word.value else ""
        if not word:
            status.value = "Please write some text first"
            page.update()
            return
        status.value = "Converting text to voice..."
        page.update()
        try:
            data = await text_to_speech(
                word,
                voice_dropdown.value or VOICES[0][0],
                int(rate_slider.value),
                int(pitch_slider.value),
            )
        except Exception:
            status.value = "Could not connect to the voice service — check your internet and try again"
            page.update()
            return
        if not data:
            status.value = "No audio received — try again"
            page.update()
            return
        remember(word)
        audio.src = data
        page.update()
        await audio.play()
        status.value = ""
        page.update()

    async def stop_audio(e):
        try:
            await audio.pause()
        except Exception:
            pass
        status.value = ""
        page.update()

    def d(e):
        field_word.value = ""
        update_counter()
        page.update()

    dele = ft.IconButton(ft.Icons.DELETE, on_click=d)
    stop_btn = ft.IconButton(ft.Icons.STOP_CIRCLE_OUTLINED,
                             on_click=stop_audio, tooltip="Stop audio")

    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ASSISTANT_OUTLINED,
        on_click=speek,
    )

    update_counter()
    refresh_history()

    page.add(
        field_word,
        ft.Row([counter, dele, stop_btn],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        voice_dropdown,
        rate_label,
        rate_slider,
        pitch_label,
        pitch_slider,
        status,
        history_column,
    )
    page.update()


ft.run(main)
