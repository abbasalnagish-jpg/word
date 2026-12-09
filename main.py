import flet as ft
from flet_audio import Audio
import edge_tts

VOICE = "en-US-ChristopherNeural"


async def text_to_speech(text):
    communicate = edge_tts.Communicate(
        text,
        VOICE,
        rate="-10%",
        pitch="-15Hz",
    )
    data = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            data += chunk["data"]
    return data


def main(page: ft.Page):
    page.title = "abbas"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_200)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_200)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.padding = 48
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

    async def speek(e):
        word = field_word.value.strip() if field_word.value else ""
        if not word:
            status.value = "اكتب نصاً أولاً"
            page.update()
            return
        status.value = "جاري تحويل النص إلى صوت..."
        page.update()
        try:
            data = await text_to_speech(word)
        except Exception:
            status.value = "تعذر الاتصال بخدمة الصوت — تأكد من الإنترنت وحاول مجدداً"
            page.update()
            return
        if not data:
            status.value = "لم يصل صوت — حاول مجدداً"
            page.update()
            return
        audio.src = data
        page.update()
        await audio.play()
        status.value = ""
        page.update()

    def d(e):
        field_word.value = ""
        page.update()

    field_word = ft.TextField(
        value="hello word!",
        hint_text="Enter the text you want to convert to voice speech.....",
        multiline=True,
        min_lines=10,
        expand=True,
        text_style=ft.TextStyle(15, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLUE_200),
    )
    dele = ft.IconButton(ft.Icons.DELETE, on_click=d)

    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ASSISTANT_OUTLINED,
        on_click=speek,
    )

    page.add(field_word, dele, status)
    page.update()


ft.run(main)
