import flet as ft
from .styles import ColorPalette, Styles, Fonts
from .components import ModernButton, TrackCard, GlassContainer
from core.player_manager import PlayerManager
from core.database import DatabaseManager
import asyncio

from .views import HomeView, LibraryView, LikesView, ResultsView

class AppLayout:
    def __init__(self, page: ft.Page, player_manager: PlayerManager, db_manager: DatabaseManager):
        self.page = page
        self.player = player_manager
        self.player.set_page(page)
        self.db = db_manager
        
        # Init Views
        self.views = {
            "home": HomeView(page, player_manager, db_manager, self.external_search),
            "library": LibraryView(page, player_manager, db_manager),
            "likes": LikesView(page, player_manager, db_manager),
            "results": ResultsView(page, player_manager, db_manager)
        }
        self.current_view = "home"
        
        # Link Back Button of Results
        self.views["results"].on_close_click = self.go_home

        # Global Search (Header) - REMOVED per user request
        # self.search_input = ft.TextField(
        #     hint_text="Pesquisar música ou colar link...",
        #     border_color="transparent",
        #     bgcolor="transparent",
        #     text_style=ft.TextStyle(color=ColorPalette.TEXT_PRIMARY),
        #     on_submit=self.handle_search,
        #     expand=True
        # )
        # self.loading_bar = ft.ProgressBar(width=None, color=ColorPalette.ACCENT, bgcolor=ColorPalette.BG_DARK, visible=False)
        # self.results_column = ft.Column(scroll=ft.ScrollMode.HIDDEN, expand=True) # Used for search results state
        
        # Player UI Elements
        self.now_playing_title = ft.Text("-", color=ColorPalette.TEXT_PRIMARY, weight="bold", no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, size=14)
        self.now_playing_artist = ft.Text("-", color=ColorPalette.TEXT_SECONDARY, size=12, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
        self.now_playing_image = ft.Image(src="https://placehold.co/60x60/18181b/ffffff?text=Music", width=60, height=60, border_radius=5)
        self.play_pause_btn = ModernButton(ft.Icons.PLAY_ARROW, self.toggle_playback, size=50)
        
        self.current_time_text = ft.Text("00:00", size=11, color=ColorPalette.TEXT_SECONDARY)
        self.total_time_text = ft.Text("00:00", size=11, color=ColorPalette.TEXT_SECONDARY)
        self.progress_slider = ft.Slider(
            min=0, max=1, value=0, 
            height=20, 
            on_change_start=self.start_drag,
            on_change_end=self.seek_track,
            active_color=ColorPalette.ACCENT,
            thumb_color=ColorPalette.TEXT_PRIMARY,
            expand=True
        )
        self.dragging = False

        # Link Player Callbacks
        self.player.on_track_change = self.update_now_playing
        self.player.on_queue_change = self.update_queue_ui
        
        # Start polling loop
        asyncio.create_task(self.progress_loop())
        
        # Content Container (swappable)
        self.body_container = ft.Container(expand=True, content=self.views["home"])

    async def progress_loop(self):
        while True:
            if self.player.is_active() and not self.dragging:
                try:
                    current_ms = self.player.get_time()
                    total_ms = self.player.get_length()
                    
                    if total_ms > 0:
                        self.progress_slider.value = current_ms / total_ms
                        self.progress_slider.update()
                        self.current_time_text.value = self.format_time(current_ms)
                        self.total_time_text.value = self.format_time(total_ms)
                        self.current_time_text.update()
                        self.total_time_text.update()
                except:
                    pass
            await asyncio.sleep(0.5)

    def format_time(self, ms):
        if ms < 0: return "00:00"
        
        seconds = int(ms / 1000)
        minutes = seconds // 60
        hours = minutes // 60
        
        seconds = seconds % 60
        minutes = minutes % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"

    def start_drag(self, e):
        self.dragging = True

    def seek_track(self, e):
        val = e.control.value
        total_ms = self.player.get_length()
        if total_ms > 0:
            seek_ms = int(total_ms * val)
            self.player.set_time(seek_ms)
        self.dragging = False

    def build(self):
        # Sidebar
        self.nav_home = self.nav_item(ft.Icons.HOME, "Início", True, self.go_home)
        self.nav_library = self.nav_item(ft.Icons.LIBRARY_MUSIC, "Biblioteca", False, self.go_library)
        self.nav_likes = self.nav_item(ft.Icons.FAVORITE, "Curtidas", False, self.go_likes)
        
        # Animated Title
        self.title_text = ft.Text(
            "ANTIGRAVITY", 
            size=24, 
            weight="bold", 
            color=ColorPalette.ACCENT, 
            font_family=Fonts.HEADING,
            animate_opacity=1000,
        )
        asyncio.create_task(self.animate_title())

        sidebar = ft.Container(
            width=250,
            bgcolor=ColorPalette.BG_SECONDARY,
            padding=20,
            content=ft.Column([
                self.title_text,
                ft.Container(height=20),
                self.nav_home,
                self.nav_library,
                self.nav_likes,
                ft.Divider(color=ColorPalette.GLASS_BORDER),
                ft.Text("PLAYLISTS", color=ColorPalette.TEXT_SECONDARY, size=12),
                ft.Container(expand=True),
                self.build_login_button()
            ])
        )
        
        # Setup Login Dialog (Lazy init)
        self.setup_login_dialog()
        
        # Check Auth on Load - DELAYED to ensure UI is ready
        asyncio.create_task(self.check_initial_auth_delayed())

        # Main Layout Structure
        return ft.Row([sidebar, ft.Column([
            # Removed Top Search Bar
            ft.Container(height=10), # Small spacer top
            
            # Dynamic Body
            self.body_container,
            
            self.build_player_bar()
        ], expand=True)], expand=True)

    async def check_initial_auth_delayed(self):
        print("DEBUG: Checking initial auth...")
        await asyncio.sleep(1.0)
        
        if self.db.is_logged_in():
            print("DEBUG: User is logged in. Updating UI.")
            try:
                user = self.db.get_user()
                if user:
                    self.update_user_ui(user)
            except Exception as e:
                print(f"DEBUG: Error updating user UI: {e}")
        else:
            print("DEBUG: User NOT logged in. Opening Dialog using page.open().")
            try:
                # Modern Flet way
                self.page.open(self.login_dialog)
                print("DEBUG: Dialog opened via page.open()")
            except Exception as e:
                print(f"DEBUG: Error opening dialog via page.open: {e}")

    # Async Navigation Handlers
    async def go_home(self, e): await self.switch_view("home")
    async def go_library(self, e): await self.switch_view("library")
    async def go_likes(self, e): await self.switch_view("likes")

    def build_player_bar(self):
        self.now_playing_container = ft.Row([
            self.now_playing_image,
            ft.Column([
                self.now_playing_title,
                self.now_playing_artist
            ], spacing=2, alignment=ft.MainAxisAlignment.CENTER, width=170),
            ft.IconButton(
                icon=ft.Icons.FAVORITE_BORDER, 
                selected_icon=ft.Icons.FAVORITE,
                icon_color=ColorPalette.TEXT_SECONDARY,
                selected_icon_color=ColorPalette.ACCENT,
                on_click=self.toggle_like_current
            )
        ], width=300, opacity=0, animate_opacity=300)

        return ft.Container(
            height=90,
            bgcolor=ColorPalette.BG_SECONDARY,
            padding=ft.padding.symmetric(horizontal=20),
            border=ft.border.only(top=ft.border.BorderSide(1, ColorPalette.GLASS_BORDER)),
            content=ft.Column([
                ft.Row([
                    self.current_time_text,
                    self.progress_slider,
                    self.total_time_text
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                
                ft.Row([
                    self.now_playing_container,
                    
                    ft.Row([
                        ModernButton(ft.Icons.SKIP_PREVIOUS, lambda e: print("Prev"), size=35),
                        self.play_pause_btn,
                        ModernButton(ft.Icons.SKIP_NEXT, self.handle_next, size=35),
                    ], alignment=ft.MainAxisAlignment.CENTER, expand=True),
                    
                    ft.Row([
                        ft.Icon(ft.Icons.VOLUME_UP, color=ColorPalette.TEXT_SECONDARY, size=20),
                        ft.Slider(min=0, max=1, value=1, on_change=lambda e: self.player.set_volume(e.control.value), width=100)
                    ], width=250, alignment=ft.MainAxisAlignment.END)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ], spacing=5, alignment=ft.MainAxisAlignment.CENTER)
        )

    async def switch_view(self, view_name):
        self.current_view = view_name
        self.body_container.content = self.views[view_name]
        
        # Update Nav Stlyes
        self.update_nav_state(self.nav_home, view_name == "home")
        self.update_nav_state(self.nav_library, view_name == "library")
        self.update_nav_state(self.nav_likes, view_name == "likes")
        
        # IMPORANT: Update body BEFORE loading data to attach controls to page
        self.body_container.update()
        
        if view_name == "likes":
            # Refresh likes
            try:
                await self.views["likes"].load_data()
            except Exception as e:
                print(f"Error loading likes: {e}")

    def update_nav_state(self, control, active):
        control.bgcolor = ft.Colors.with_opacity(0.1 if active else 0, ColorPalette.ACCENT) if active else None
        control.content.controls[0].color = ColorPalette.TEXT_PRIMARY if active else ColorPalette.TEXT_SECONDARY
        control.content.controls[1].color = ColorPalette.TEXT_PRIMARY if active else ColorPalette.TEXT_SECONDARY
        control.update()

    def nav_item(self, icon, text, active=False, on_click=None):
        color = ColorPalette.TEXT_PRIMARY if active else ColorPalette.TEXT_SECONDARY
        return ft.Container(
            content=ft.Row([
                ft.Icon(icon, color=color, size=20),
                ft.Text(text, color=color, size=14)
            ]),
            padding=10,
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.1 if active else 0, ColorPalette.ACCENT) if active else None,
            on_click=on_click if on_click else lambda e: print(f"Clicked {text} (Not implemented yet)")
        )

    async def external_search(self, query):
        await self.handle_search_query(query)

    async def handle_search_query(self, query):
        if not query: return
        
        # Switch to Results View
        await self.switch_view("results")
        self.views["results"].show_loading()
        
        try:
            track = await self.player.resolver.resolve_query(query)
            self.views["results"].show_results(track)
            
            if track:
                await self.play_track_from_card(track)
            
        except Exception as ex:
            print(f"Search error: {ex}")
            # Show error in results view?
            # self.views["results"].show_error(str(ex))

    def play_track(self, track):
        pass

    async def play_track_from_card(self, track):
        await self.player.play_track(track)

    async def update_now_playing(self, track):
        if not track:
            return
        self.now_playing_title.value = track.get('title', 'Unknown')
        self.now_playing_artist.value = track.get('author', '-')
        self.now_playing_image.src = track.get('thumbnail') or "https://placehold.co/60x60/18181b/ffffff?text=Music"
        self.play_pause_btn.content.name = ft.Icons.PAUSE
        
        # Show container
        self.now_playing_container.opacity = 1
        self.now_playing_container.update()
        
        self.page.update()

    def update_queue_ui(self):
        pass

    async def handle_next(self, e):
        await self.player.play_next()

    def toggle_playback(self, e):
        if self.player.is_playing:
            self.player.pause()
            self.play_pause_btn.content.name = ft.Icons.PLAY_ARROW
        else:
            self.player.resume()
            self.play_pause_btn.content.name = ft.Icons.PAUSE
        self.play_pause_btn.update()

    # --- Auth & DB Methods ---
    
    def build_login_button(self):
        self.login_btn = ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.LOGIN, color=ColorPalette.TEXT_PRIMARY, size=20),
                ft.Text("Entrar com Google", color=ColorPalette.TEXT_PRIMARY, size=14)
            ]),
            padding=10,
            border_radius=10,
            bgcolor=ColorPalette.ACCENT,
            on_click=self.handle_login,
            ink=True,
            border=ft.border.all(1, ColorPalette.GLASS_BORDER)
        )
        return self.login_btn

    async def handle_login(self, e):
        print("DEBUG: Login Button Clicked")
        await self.perform_login()

    async def perform_login(self):
        # Common login Logic
        if self.login_dialog.open:
            try:
                # The error text is now at index 6 in the new dialog structure
                self.login_dialog.content.content.controls[6].value = "Conectando..." # Feedback on modal
                self.login_dialog.content.content.controls[6].update()
            except:
                self.page.update()
        else:
            self.login_btn.content.controls[1].value = "Conectando..."
            self.login_btn.update()
            
        try:
            user = await self.db.login_with_google()
            if user:
                self.update_user_ui(user)
                if self.login_dialog.open:
                    self.login_dialog.open = False
                    self.page.update()
            else:
                if self.login_dialog.open:
                    # The error text is now at index 6 in the new dialog structure
                    self.login_dialog.content.content.controls[6].value = "Erro no Login"
                    self.login_dialog.content.content.controls[6].update()
                    self.page.update() # Use page update to be safe
                    
        except Exception as ex:
            print(f"Login error: {ex}")
            if self.login_dialog.open:
                self.login_dialog.content.content.controls[6].value = f"Erro: {ex}"
                self.login_dialog.content.content.controls[6].update()
                self.page.update()

    def update_user_ui(self, user):
        meta = user.user_metadata
        full_name = meta.get('full_name') or meta.get('name') or user.email.split('@')[0]
        avatar_url = meta.get('avatar_url') or meta.get('picture')
        
        self.login_btn.content.controls[1].value = full_name
        if avatar_url:
            self.login_btn.content.controls[0] = ft.CircleAvatar(foreground_image_src=avatar_url, radius=12)
        else:
            self.login_btn.content.controls[0].name = ft.Icons.PERSON
        
        self.login_btn.bgcolor = ColorPalette.BG_DARK
        self.login_btn.on_click = self.show_logout_options 
        self.login_btn.update()

    async def show_logout_options(self, e):
        # Create a simple confirmation dialog or menu
        # For now, let's just log out or show a modal
        
        def confirm_logout(e):
             asyncio.create_task(self.perform_logout())
             self.page.dialog.open = False
             self.page.update()

        logout_dialog = ft.AlertDialog(
            title=ft.Text("Sair da conta?"),
            content=ft.Text("Você será desconectado."),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.close_dialog(logout_dialog)),
                ft.TextButton("Sair", on_click=confirm_logout, style=ft.ButtonStyle(color="red")),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.dialog = logout_dialog
        logout_dialog.open = True
        self.page.update()

    def close_dialog(self, dialog):
        dialog.open = False
        self.page.update()
        # Restore login dialog as main dialog
        self.page.dialog = self.login_dialog

    async def perform_logout(self):
        await self.db.sign_out()
        
        # Reset UI
        self.login_btn.content.controls[1].value = "Entrar com Google"
        self.login_btn.content.controls[0] = ft.Icon(ft.Icons.LOGIN, color=ColorPalette.TEXT_PRIMARY, size=20)
        self.login_btn.bgcolor = None
        self.login_btn.on_click = self.on_dialog_login_click # Rebind to login trigger
        self.login_btn.update()
        
        # Show Login Dialog
        # Restore references
        self.setup_login_dialog() 
        self.login_dialog.open = True
        self.page.update()

    async def toggle_like_current(self, e):
        if not self.db.is_logged_in():
            self.login_dialog.open = True
            self.page.update()
            return
            
        current = self.player.current_track
        if not current: return
        
        is_liked = await self.db.toggle_like(current)
        e.control.selected = is_liked
        e.control.update()

    # --- New Auth & Effect Methods ---
    
    def setup_login_dialog(self):
        # Modern, Glassmorphism Login Dialog
        msg_content = ft.Column([
            ft.Icon(ft.Icons.ROCKET_LAUNCH, size=60, color=ColorPalette.ACCENT),
            ft.Text("Bem-vindo de volta!", size=24, weight="bold", color=ColorPalette.TEXT_PRIMARY),
            ft.Text("Conecte-se para salvar suas músicas e playlists na nuvem.", 
                    size=14, color=ColorPalette.TEXT_SECONDARY, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.LOGIN, color="#000000"), 
                    ft.Text("Entrar com Google", color="#000000", weight="bold")
                ], alignment=ft.MainAxisAlignment.CENTER),
                bgcolor="#FFFFFF", # Google White
                border_radius=25,
                padding=15,
                width=250,
                on_click=self.on_dialog_login_click,
                ink=True,
                shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.2, "black"))
            ),
            ft.Container(height=10),
            ft.TextButton("Continuar como Visitante", on_click=self.close_login_dialog, 
                          style=ft.ButtonStyle(color=ColorPalette.TEXT_SECONDARY)),
            # Error Text maintained at index 6 for compatibility with error handling logic
            ft.Text("", size=12, color="red") 
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, spacing=15)

        glass_card = ft.Container(
            content=msg_content,
            padding=40,
            width=400,
            height=450,
            alignment=ft.alignment.center, # Ensure content is centered in container
            border_radius=20,
            bgcolor=ft.Colors.with_opacity(0.1, "#FFFFFF"), # Glass effect base
            blur=ft.Blur(20, 20, ft.BlurTileMode.MIRROR),
            border=ft.border.all(1, ft.Colors.with_opacity(0.2, "#FFFFFF")),
            shadow=ft.BoxShadow(blur_radius=50, color="#000000")
        )

        self.login_dialog = ft.AlertDialog(
            content=glass_card,
            modal=True,
            bgcolor="transparent", # Removing default dialog styling
            content_padding=0,
            # No actions here, buttons are inside the card for better layout control
        )
        self.page.dialog = self.login_dialog

    async def on_dialog_login_click(self, e):
        await self.perform_login()

    def close_login_dialog(self, e):
        self.login_dialog.open = False
        self.page.update()

    async def perform_login(self):
        # Common login Logic
        # Update UI feedback handled by caller or here if generic
        
        try:
            user = await self.db.login_with_google()
            if user:
                self.update_user_ui(user)
                if self.login_dialog.open:
                    self.login_dialog.open = False
                    self.page.update()
            else:
                # Handle error feedback in dialog if open
                if self.login_dialog.open:
                    # Finds the error text control (Index 6 in new layout)
                    self.login_dialog.content.content.controls[6].value = "Erro ao iniciar o login."
                    self.login_dialog.content.update()
                    
        except Exception as ex:
            print(f"Login error: {ex}")
            if self.login_dialog.open:
                 self.login_dialog.content.content.controls[6].value = "Erro inesperado."
                 self.login_dialog.content.update()
                 
    # Re-link login button (Method build_login_button remains)

    # async def check_initial_auth(self):
    #     # Replaced by check_initial_auth_delayed
    #     pass

    async def animate_title(self):
        while True:
            try:
                if self.title_text.page: # Check if mounted
                    self.title_text.opacity = 0.5
                    self.title_text.update()
                    await asyncio.sleep(1)
                    self.title_text.opacity = 1.0
                    self.title_text.update()
                else:
                    # Wait for mount
                    await asyncio.sleep(0.5)
            except Exception:
                # Silently ignore update errors during shutdown/startup
                await asyncio.sleep(1)
            await asyncio.sleep(1)

    async def load_liked_songs(self, e):
        # Switch 'active' state of nav items visually (manual toggle)
        # TODO: Refactor nav state management
        
        self.loading_bar.visible = True
        self.loading_bar.update()
        self.results_area.controls.clear()
        
        tracks = await self.db.get_liked_tracks()
        
        if tracks:
            for t in tracks:
                self.results_area.controls.append(
                    TrackCard(t, on_click=self.play_track_from_card)
                )
        else:
             self.results_area.controls.append(ft.Text("No liked songs yet.", color=ColorPalette.TEXT_SECONDARY))
             
        self.loading_bar.visible = False
        self.loading_bar.update()
        self.results_area.update()
