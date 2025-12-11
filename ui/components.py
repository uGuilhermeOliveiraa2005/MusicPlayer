import flet as ft
from .styles import ColorPalette, Styles

class GlassContainer(ft.Container):
    def __init__(self, content, **kwargs):
        kwargs.setdefault("padding", 20)
        kwargs.setdefault("border_radius", 15)
        kwargs.setdefault("bgcolor", ColorPalette.GLASS)
        kwargs.setdefault("border", ft.border.all(1, ColorPalette.GLASS_BORDER))
        kwargs.setdefault("blur", ft.Blur(10, 10, ft.BlurTileMode.MIRROR))
        
        super().__init__(
            content=content,
            **kwargs
        )

class TrackCard(ft.Container):
    def __init__(self, track: dict, on_click, **kwargs):
        async def handle_click(e):
            await on_click(track)
            
        kwargs.setdefault("padding", 20)
        kwargs.setdefault("border_radius", 10)
        kwargs.setdefault("animate", ft.Animation(200, "easeOut"))
        kwargs.setdefault("on_click", handle_click)
        
        super().__init__(
            **kwargs
        )
        self.track = track
        
        self.content = ft.Row(
            controls=[
                ft.Image(
                    src=track.get('thumbnail') or "https://placehold.co/50x50/18181b/ffffff?text=Track",
                    width=50,
                    height=50,
                    border_radius=5,
                    fit=ft.ImageFit.COVER,
                ),
                ft.Column(
                    controls=[
                        ft.Text(
                            track.get('title', 'Unknown Title'),
                            width=200,
                            size=14,
                            weight="bold",
                            no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            color=ColorPalette.TEXT_PRIMARY
                        ),
                        ft.Text(
                            track.get('author', 'Unknown Artist'),
                            size=12,
                            color=ColorPalette.TEXT_SECONDARY
                        ),
                    ],
                    spacing=2,
                )
            ]
        )

    def hover_on(self):
        self.bgcolor = ft.Colors.with_opacity(0.1, ColorPalette.ACCENT)
        self.update()

    def hover_off(self):
        self.bgcolor = None
        self.update()

class ModernButton(ft.Container):
    def __init__(self, icon, on_click, size=40):
        super().__init__(
            content=ft.Icon(icon, color=ColorPalette.TEXT_PRIMARY),
            width=size,
            height=size,
            border_radius=size/2,
            bgcolor=ColorPalette.GLASS,
            on_click=on_click,
            alignment=ft.alignment.center,
            ink=True,
            border=ft.border.all(1, ColorPalette.GLASS_BORDER),
        )
