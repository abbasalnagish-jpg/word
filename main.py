import flet as ft
import edge_tts

VOICE = "en-US-ChristopherNeural"


async def text_to_speech(text):
    communicate = edge_tts.Communicate(
        text,
        VOICE,
        rate="-10%",
        pitch="-15Hz",
    )
    await communicate.save("speech.mp3")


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

    async def speek(e):
        word = field_word.value
        if not word:
            return
        await text_to_speech(word)
        audio = ft.Audio(src="speech.mp3", autoplay=True)
        page.overlay.append(audio)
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

    page.add(field_word, dele)
    page.update()


ft.run(main)
