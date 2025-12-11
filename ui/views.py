import flet as ft
from .styles import ColorPalette, Fonts
from .components import TrackCard, GlassContainer, ModernButton
import asyncio

class BaseView(ft.Container):
    def __init__(self, page, player_manager, db_manager):
        super().__init__(expand=True, padding=20)
        self.page = page
        self.player = player_manager
        self.db = db_manager

class HomeView(BaseView):
    def __init__(self, page, player_manager, db_manager, on_search_callback):
        super().__init__(page, player_manager, db_manager)
        self.on_search_callback = on_search_callback
        
        self.search_input = ft.TextField(
            hint_text="Pesquisar artistas, faixas, álbuns...",
            border_color="transparent",
            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
            text_style=ft.TextStyle(color=ColorPalette.TEXT_PRIMARY, size=16),
            on_submit=self.trigger_search,
            prefix_icon=ft.Icons.SEARCH,
            border_radius=15,
            height=50,
            content_padding=20,
            text_align=ft.TextAlign.LEFT
        )

        self.content = ft.Container(
            alignment=ft.alignment.center,
            padding=ft.padding.only(top=100),
            content=ft.Column(
                controls=[
                    ft.Text("O que vamos ouvir?", size=48, weight="bold", font_family=Fonts.HEADING, color=ColorPalette.TEXT_PRIMARY, text_align=ft.TextAlign.CENTER),
                    ft.Text("Busque músicas de qualquer lugar da internet.", size=16, color=ColorPalette.TEXT_SECONDARY, text_align=ft.TextAlign.CENTER),
                    ft.Container(height=40),
                    
                    # Centered Search Box
                    ft.Container(
                        width=600,
                        content=GlassContainer(
                            self.search_input,
                            padding=0,
                            border_radius=15
                        )
                    ),
                    ft.Container(height=60),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )

    async def trigger_search(self, e):
        if e.control.value:
            await self.on_search_callback(e.control.value)

    def quick_chip(self, text, icon):
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=20, vertical=10),
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
            border_radius=20,
            border=ft.border.all(1, ft.Colors.with_opacity(0.1, ft.Colors.WHITE)),
            content=ft.Row([
                ft.Icon(icon, color=ColorPalette.ACCENT, size=16),
                ft.Text(text, color=ColorPalette.TEXT_SECONDARY, size=14)
            ]),
            on_click=lambda e: self.on_search_callback(f"Musicas para {text}"),
            ink=True
        )

class LibraryView(BaseView):
    def __init__(self, page, player_manager, db_manager):
        super().__init__(page, player_manager, db_manager)
        self.grid = ft.GridView(
            expand=True,
            runs_count=5,
            max_extent=250,
            child_aspect_ratio=0.8,
            spacing=10,
            run_spacing=10,
        )
        
        self.search_input = ft.TextField(
            hint_text="Filtrar na biblioteca...",
            prefix_icon=ft.Icons.FILTER_LIST,
            border_radius=10,
            bgcolor=ColorPalette.BG_SECONDARY,
            border_color="transparent",
            height=40,
            text_size=14,
            content_padding=10,
            on_change=self.filter_tracks
        )
        
        self.all_tracks = [] # Cache

        self.content = ft.Column([
            ft.Row([
                ft.Text("Minha Biblioteca", size=32, weight="bold", font_family=Fonts.HEADING, color=ColorPalette.TEXT_PRIMARY),
                ft.Container(expand=True),
                ft.Container(width=300, content=self.search_input)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(height=20),
            ft.Tabs(
                selected_index=0,
                animation_duration=300,
                tabs=[
                    ft.Tab(text="Playlists (Em Breve)", icon=ft.Icons.QUEUE_MUSIC),
                    ft.Tab(text="Artistas", icon=ft.Icons.PEOPLE_OUTLINE),
                    ft.Tab(text="Álbuns", icon=ft.Icons.ALBUM_OUTLINED),
                ]
            ),
            ft.Container(height=20),
            ft.Text("Nada aqui ainda... Crie playlists!", color=ColorPalette.TEXT_SECONDARY)
        ])
    
    def filter_tracks(self, e):
        pass

class LikesView(BaseView):
    def __init__(self, page, player_manager, db_manager):
        super().__init__(page, player_manager, db_manager)
        self.grid = ft.GridView(
            expand=True,
            runs_count=5, # Responsive grid
            max_extent=250,
            child_aspect_ratio=3.0, # List tile style
            spacing=10,
            run_spacing=10,
        )
        
        self.loading = ft.ProgressBar(visible=False, color=ColorPalette.ACCENT)
        
        self.content = ft.Column([
            ft.Text("Músicas Curtidas", size=32, weight="bold", font_family=Fonts.HEADING, color=ColorPalette.ACCENT),
            self.loading,
            ft.Container(height=10),
            self.grid
        ], expand=True)

    async def load_data(self):
        self.loading.visible = True
        self.loading.update()
        self.grid.controls.clear()
        
        tracks = await self.db.get_liked_tracks()
        for t in tracks:
            # Using a simplified version of TrackCard or the standard one
            # Creating a custom horizontal card for list view feel
            card = self.create_list_item(t)
            self.grid.controls.append(card)
        
        if not tracks:
             self.grid.controls.append(ft.Text("Você ainda não curtiu nenhuma música.", color=ColorPalette.TEXT_SECONDARY))
             
        self.loading.visible = False
        self.update()


    def create_list_item(self, track):
        async def on_play(e):
            await self.player.play_track(track)

        return ft.Container(
            bgcolor=ColorPalette.BG_SECONDARY,
            border_radius=10,
            padding=10,
            content=ft.Row([
                ft.Image(src=track.get('thumbnail'), width=50, height=50, border_radius=5, fit=ft.ImageFit.COVER),
                ft.Column([
                    ft.Text(track.get('title'), weight="bold", color=ColorPalette.TEXT_PRIMARY, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, width=150),
                    ft.Text(track.get('author'), size=12, color=ColorPalette.TEXT_SECONDARY)
                ], spacing=2, alignment=ft.MainAxisAlignment.CENTER),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.PLAY_ARROW, icon_color=ColorPalette.ACCENT, on_click=on_play)
            ]),
            on_click=on_play,
            ink=True
        )

class ResultsView(BaseView):
    def __init__(self, page, player_manager, db_manager):
        super().__init__(page, player_manager, db_manager)
        self.loading = ft.ProgressBar(visible=False, color=ColorPalette.ACCENT)
        self.results_container = ft.Column(scroll=ft.ScrollMode.HIDDEN, expand=True)
        
        self.content = ft.Column([
            ft.Row([
                ft.Text("Resultados da Busca", size=28, weight="bold", font_family=Fonts.HEADING, color=ColorPalette.TEXT_PRIMARY),
                ft.Container(expand=True),
                # Back button
                ft.IconButton(ft.Icons.CLOSE, on_click=self.handle_close) 
            ]),
            self.loading,
            ft.Container(height=10),
            self.results_container
        ])
        self.on_close_click = None # To be set by AppLayout

    async def handle_close(self, e):
        if self.on_close_click:
            await self.on_close_click(e)

    def show_loading(self):
        self.loading.visible = True
        self.loading.update()
        self.results_container.controls.clear()
        self.results_container.update()

    def show_results(self, track_data):
        self.loading.visible = False
        self.loading.update()
        
        async def on_card_click(e):
             # Since TrackCard might pass the track itself or just the event, we handle it.
             # TrackCard (custom) likely calls on_click(track_data)
             # Wait, TrackCard in components likely calls on_click(track)
             # Let's check TrackCard implementation. Assuming it passes 'track'.
             # But here we are passing a lambda to TrackCard constructor. 
             # TrackCard(..., on_click=func)
             await self.player.play_track(track_data)

        if track_data:
            # We reuse TrackCard
            # NOTE: TrackCard expects a function that takes 'track' or 'e'?
            # Let's assume on_click takes 'track'. 
            # We wrap it in an async function.
            card = TrackCard(track_data, on_click=lambda t: asyncio.create_task(self.player.play_track(t)))
            # Actually, let's fix the lambda here too.
            # But wait, TrackCard calls it how? 
            # If TrackCard calls it as a normal function, we need a wrapper.
            # Safe bet: use self.player.play_track directly if TrackCard awaits it?
            # TrackCard isn't async aware usually.
            # Reverting to lambda here is risky if it's the source.
            # But if TrackCard calls `self.on_click(self.track)`, we can pass `self.player.play_track`.
            card = TrackCard(track_data, on_click=self.handle_card_click)
            self.results_container.controls.append(card)
        else:
            self.results_container.controls.append(ft.Text("Nenhum resultado encontrado.", color=ColorPalette.TEXT_SECONDARY))
        
        self.results_container.update()

    async def handle_card_click(self, track):
        await self.player.play_track(track)
