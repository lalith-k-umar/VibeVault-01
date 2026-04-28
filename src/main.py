import flet as ft
import httpx
import asyncio

API_URL = "http://10.102.180.248:8000"

# ─── Spotify palette ───────────────────────────────────────────────────────────
BG_PRIMARY   = "#121212"
BG_SECONDARY = "#181818"
BG_CARD      = "#282828"
BG_HOVER     = "#333333"
ACCENT       = "#1DB954"
TEXT_PRIMARY = "#FFFFFF"
TEXT_MUTED   = "#B3B3B3"
TEXT_DIM     = "#727272"

MOOD_META = {
    "happy":    {"icon": ft.Icons.SENTIMENT_VERY_SATISFIED, "color": "#FFD700"},
    "sad":      {"icon": ft.Icons.SENTIMENT_DISSATISFIED,   "color": "#5C85D6"},
    "travel":   {"icon": ft.Icons.FLIGHT,                   "color": "#1DB954"},
    "energy":   {"icon": ft.Icons.BOLT,                     "color": "#FF6B35"},
    "romantic": {"icon": ft.Icons.FAVORITE,                 "color": "#FF4D6D"},
    "fun":      {"icon": ft.Icons.CELEBRATION,              "color": "#A855F7"},
}


def main(page: ft.Page):
    page.title   = "Mood Music"
    page.bgcolor = BG_PRIMARY
    page.padding = 0
    page.window.width  = 420
    page.window.height = 780
    page.fonts = {
        "Nunito": "https://fonts.gstatic.com/s/nunito/v26/XRXI3I6Li01BKofiOc5wtlZ2di8HDOUhdTQ3j6zbXWjgeg.woff2"
    }
    page.theme = ft.Theme(font_family="Nunito")

    active_mood = {"current": None}

    song_list   = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO)
    now_playing = ft.Text("", color=TEXT_MUTED, size=12, italic=True)
    song_count  = ft.Text("", color=TEXT_DIM,   size=11)

    loading_ring = ft.ProgressRing(
        width=28, height=28, stroke_width=3,
        color=ACCENT, visible=False,
    )

    results_panel = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("Recommendations", color=TEXT_PRIMARY,
                                size=16, weight=ft.FontWeight.BOLD),
                        loading_ring,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [now_playing, song_count],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Divider(height=1, color=BG_HOVER),
                ft.Container(content=song_list, height=320),
            ],
            spacing=10,
        ),
        bgcolor=BG_SECONDARY,
        border_radius=12,
        padding=ft.padding.all(20),
        visible=False,
    )

    # ── Song card ──────────────────────────────────────────────────────────────
    def build_song_card(index: int, name: str, artist: str, url: str) -> ft.Container:
        has_url = bool(url and url.startswith("http"))

        # ft.IconButton has a native `url` prop — most reliable in Flet 0.80+
        # No on_click needed — Flet handles the launch natively via url=
        spotify_btn = ft.IconButton(
            icon=ft.Icons.OPEN_IN_NEW,
            icon_color=ACCENT,
            icon_size=16,
            tooltip="Open in Spotify",
            url=url if has_url else None,
            visible=has_url,
            style=ft.ButtonStyle(
                bgcolor=BG_CARD,
                padding=ft.padding.all(4),
                shape=ft.CircleBorder(),
            ),
        )

        card = ft.Container(
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Text(str(index), color=TEXT_DIM, size=13,
                                        weight=ft.FontWeight.W_500),
                        width=24,
                        alignment=ft.Alignment.CENTER_RIGHT,
                    ),
                    ft.Container(width=10),
                    ft.Container(
                        content=ft.Icon(ft.Icons.MUSIC_NOTE, color=ACCENT, size=16),
                        width=34, height=34,
                        bgcolor=BG_CARD,
                        border_radius=4,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Container(width=10),
                    ft.Column(
                        [
                            ft.Text(name,   color=TEXT_PRIMARY, size=14,
                                    weight=ft.FontWeight.W_500,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS),
                            ft.Text(artist, color=TEXT_MUTED, size=12,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    spotify_btn,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=BG_SECONDARY,
            border_radius=8,
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
        )

        def on_hover(e):
            e.control.bgcolor = BG_HOVER if e.data == "true" else BG_SECONDARY
            page.update()

        card.on_hover = on_hover
        return card
    #bottom nav
    def nav_item(icon, label, active=False):
        color = ACCENT if active else TEXT_DIM
        return ft.Column(
            [
                ft.Icon(icon, color=color, size=22),
                ft.Text(label, color=color, size=10),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=2,
    )

    nav_bar = ft.Container(
    content=ft.Row(
        [
            nav_item(ft.Icons.HOME,           "Home",    active=True),
            nav_item(ft.Icons.SEARCH,         "Search"),
            nav_item(ft.Icons.LIBRARY_MUSIC,  "Library"),
            nav_item(ft.Icons.PERSON_OUTLINE, "Profile"),
        ],
        alignment=ft.MainAxisAlignment.SPACE_AROUND,
    ),
    bgcolor=BG_SECONDARY,
    padding=ft.padding.symmetric(horizontal=20, vertical=20),
    border=ft.border.only(top=ft.BorderSide(1, BG_HOVER)),
)

    # ── Mood buttons ───────────────────────────────────────────────────────────
    mood_buttons: dict = {}

    def set_active_button(mood: str):
        for m, btn in mood_buttons.items():
            is_active        = (m == mood)
            btn.bgcolor      = MOOD_META[m]["color"] if is_active else BG_CARD
            btn.border       = ft.border.all(2, MOOD_META[m]["color"] if is_active else "transparent")
            row              = btn.content
            icon_ctrl        = row.controls[0]
            label_ctrl       = row.controls[1]
            icon_ctrl.color  = TEXT_PRIMARY if is_active else MOOD_META[m]["color"]
            label_ctrl.color = TEXT_PRIMARY if is_active else TEXT_MUTED
        page.update()

    async def get_music(mood: str):
        set_active_button(mood)
        active_mood["current"]    = mood
        loading_ring.visible      = True
        results_panel.visible     = True
        song_list.controls.clear()
        now_playing.value         = f"Loading {mood} vibes…"
        song_count.value          = ""
        page.update()

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{API_URL}/recommend/{mood}")
                response.raise_for_status()
                data = response.json()

            songs = data.get("songs", [])
            song_list.controls.clear()

            if songs:
                for i, song in enumerate(songs, start=1):
                    song_list.controls.append(
                        build_song_card(
                            i,
                            song.get("name",   "Unknown"),
                            song.get("artist", "Unknown"),
                            song.get("url",    ""),
                        )
                    )
                now_playing.value = f"Results for  •  {mood.upper()}"
                song_count.value  = f"{len(songs)} songs"
            else:
                song_list.controls.append(
                    ft.Text("No songs found for this mood.", color=TEXT_MUTED, size=13)
                )
                now_playing.value = "No results"

        except httpx.RequestError:
            song_list.controls.clear()
            song_list.controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Icon(ft.Icons.WIFI_OFF, color=TEXT_DIM, size=32),
                            ft.Text("Can't reach server", color=TEXT_MUTED, size=13),
                            ft.Text("Check API_URL and network.", color=TEXT_DIM, size=11),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    alignment=ft.Alignment.CENTER,
                    padding=ft.padding.all(20),
                )
            )
            now_playing.value = "Connection error"

        except Exception as ex:
            song_list.controls.clear()
            song_list.controls.append(
                ft.Text(f"Error: {ex}", color="#FF4D6D", size=12)
            )
            now_playing.value = "Something went wrong"

        finally:
            loading_ring.visible = False
            page.update()

    def build_mood_button(mood: str) -> ft.Container:
        meta = MOOD_META[mood]
        btn = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(meta["icon"], color=meta["color"], size=16),
                    ft.Text(mood.capitalize(), color=TEXT_MUTED, size=13,
                            weight=ft.FontWeight.W_500),
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=BG_CARD,
            border_radius=50,
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            border=ft.border.all(2, "transparent"),
            animate=ft.Animation(150, ft.AnimationCurve.EASE_IN_OUT),
        )

        def on_click(e, m=mood):
            asyncio.ensure_future(get_music(m))

        def on_hover(e, m=mood):
            if active_mood["current"] != m:
                e.control.bgcolor = BG_HOVER if e.data == "true" else BG_CARD
                page.update()

        btn.on_click = on_click
        btn.on_hover = on_hover
        mood_buttons[mood] = btn
        return btn

    # ── Header ─────────────────────────────────────────────────────────────────
    header = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.HEADPHONES, color=ACCENT, size=22),
                    bgcolor=BG_CARD,
                    border_radius=50,
                    padding=ft.padding.all(10),
                ),
                ft.Column(
                    [
                        ft.Text("Mood Music", color=TEXT_PRIMARY, size=20,
                                weight=ft.FontWeight.BOLD),
                        ft.Text("Powered by your feelings", color=TEXT_DIM, size=11),
                    ],
                    spacing=0,
                    expand=True,
                ),
                
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        ),
        padding=ft.padding.only(left=20, right=20, top=24, bottom=8),
    )

    # ── Mood grid ──────────────────────────────────────────────────────────────
    moods     = list(MOOD_META.keys())
    mood_rows = []
    for i in range(0, len(moods), 2):
        pair = moods[i : i + 2]
        mood_rows.append(
            ft.Row(
                [build_mood_button(m) for m in pair],
                spacing=10,
                alignment=ft.MainAxisAlignment.START,
            )
        )

    mood_section = ft.Container(
        content=ft.Column(
            [
                ft.Text("How are you feeling?", color=TEXT_PRIMARY,
                        size=18, weight=ft.FontWeight.BOLD),
                ft.Text("Pick a mood to get your playlist.", color=TEXT_MUTED, size=12),
                ft.Container(height=4),
                *mood_rows,
            ],
            spacing=10,
        ),
        padding=ft.padding.symmetric(horizontal=20, vertical=16),
    )

    # ── Assemble ───────────────────────────────────────────────────────────────
    page.add(
        ft.Column(
            [
                header,
                ft.Container(
                    content=ft.Column(
                        [
                            mood_section,
                            ft.Container(
                                content=results_panel,
                                padding=ft.padding.symmetric(horizontal=20),
                            ),
                        ],
                        spacing=0,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                    expand=True,
                ),
                nav_bar
            ],
            spacing=0,
            expand=True,
        )
    )


ft.run(main)
