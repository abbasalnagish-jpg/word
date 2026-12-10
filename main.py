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
    page.padding = 20
    page.spacing = 14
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

    status = ft.Text("", size=13)
    counter = ft.Text("", size=12)
    progress = ft.ProgressRing(width=18, height=18, visible=False)

    def set_busy(busy):
        # أثناء التحويل: عطّل زر النطق وأظهر مؤشر التحميل
        # حتى لا يضغط المستخدم مرتين وهو منتظر
        speak_btn.disabled = busy
        progress.visible = busy

    def update_counter():
        text = field_word.value or ""
        words = len(text.split())
        counter.value = f"{words} words — {len(text)} characters"

    def on_text_change(e):
        update_counter()
        page.update()

    field_word = ft.TextField(
        label="Text",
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

    rate_value = ft.Text("-10%", weight=ft.FontWeight.BOLD)
    pitch_value = ft.Text("-15Hz", weight=ft.FontWeight.BOLD)

    def on_rate_change(e):
        rate_value.value = f"{int(rate_slider.value):+d}%"
        page.update()

    def on_pitch_change(e):
        pitch_value.value = f"{int(pitch_slider.value):+d}Hz"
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
                ft.Row(
                    [
                        ft.Text("Recent texts:",
                                weight=ft.FontWeight.BOLD),
                        ft.TextButton("Clear", on_click=clear_history),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )
        for item in history:
            history_column.controls.append(
                ft.TextButton(
                    text=item if len(item) <= 60 else item[:60] + "...",
                    on_click=lambda e, t=item: load_from_history(t),
                )
            )

    def clear_history(e):
        history.clear()
        save_history(history)
        refresh_history()
        page.update()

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
        set_busy(True)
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
            set_busy(False)
            status.value = ("Could not connect to the voice service — "
                            "check your internet and try again")
            page.update()
            return
        if not data:
            set_busy(False)
            status.value = "No audio received — try again"
            page.update()
            return
        remember(word)
        audio.src = data
        page.update()
        await audio.play()
        set_busy(False)
        status.value = "Playing..."
        page.update()

    async def stop_audio(e):
        try:
            await audio.pause()
        except Exception:
            pass
        status.value = ""
        page.update()

    def on_audio_state(e):
        # لما الصوت يخلص أو يقيف، نمسح كلمة Playing
        state = str(getattr(e, "data", "")).lower()
        if state in ("completed", "stopped", "paused"):
            status.value = ""
            page.update()

    audio.on_state_change = on_audio_state

    def d(e):
        field_word.value = ""
        update_counter()
        page.update()

    dele = ft.IconButton(ft.Icons.DELETE, on_click=d,
                         tooltip="Clear text")

    # زر نطق كبير وواضح بدل الزر العائم الغامض
    speak_btn = ft.FilledButton(
        "Speak",
        icon=ft.Icons.PLAY_ARROW,
        on_click=speek,
        expand=True,
        height=52,
    )
    stop_btn = ft.OutlinedButton(
        "Stop",
        icon=ft.Icons.STOP,
        on_click=stop_audio,
        height=52,
    )

    # بطاقة تجمع إعدادات الصوت في مكان واحد مرتب
    settings_card = ft.Card(
        content=ft.Container(
            padding=16,
            content=ft.Column(
                spacing=10,
                controls=[
                    voice_dropdown,
                    ft.Row(
                        [ft.Text("Speed"), rate_value],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    rate_slider,
                    ft.Row(
                        [ft.Text("Pitch (depth)"), pitch_value],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    pitch_slider,
                ],
            ),
        )
    )

    update_counter()
    refresh_history()

    page.add(
        field_word,
        ft.Row([counter, dele],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Row([speak_btn, stop_btn], spacing=10),
        ft.Row([progress, status], spacing=8),
        settings_card,
        history_column,
    )
    page.update()


ft.run(main)
