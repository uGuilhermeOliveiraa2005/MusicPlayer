import flet as ft
from ui.app_layout import AppLayout
from core.player_manager import PlayerManager
from core.database import DatabaseManager

# Supabase Credentials (PROTOTYPE ONLY - Use env vars in production)
SUPABASE_URL = "https://cnghsdmwglhinjtifsmr.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImNuZ2hzZG13Z2xoaW5qdGlmc21yIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjUzNjk1NTcsImV4cCI6MjA4MDk0NTU1N30.MMlW7E1gqrEgMbbEitG8zTpiISqJ-yrqIt5A3O7m3ig"

async def main(page: ft.Page):
    page.title = "Antigravity Music"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_min_width = 800
    page.window_min_height = 600
    
    # Initialize Core Services
    db_manager = DatabaseManager(SUPABASE_URL, SUPABASE_KEY)
    player_manager = PlayerManager(page)
    
    # Initialize UI
    layout = AppLayout(page, player_manager, db_manager)
    
    page.add(layout.build())
    page.update()

if __name__ == "__main__":
    ft.app(target=main)
