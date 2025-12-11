import flet as ft

class ColorPalette:
    BG_DARK = "#0f0f13"
    BG_SECONDARY = "#18181b"
    ACCENT = "#8b5cf6" # Violet
    ACCENT_HOVER = "#7c3aed"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#a1a1aa"
    GLASS = ft.Colors.with_opacity(0.1, "#ffffff")
    GLASS_BORDER = ft.Colors.with_opacity(0.2, "#ffffff")
    
    # Gradients
    GRADIENT_MAIN = ft.LinearGradient(
        begin=ft.alignment.top_left,
        end=ft.alignment.bottom_right,
        colors=["#8b5cf6", "#ec4899"], # Violet to Pink
    )

class Fonts:
    HEADING = "Roboto" # Provided by Flet generally or system
    BODY = "Open Sans"

class Styles:
    OFFSET_SHADOW = ft.BoxShadow(
        spread_radius=1,
        blur_radius=10,
        color=ft.Colors.with_opacity(0.3, "#000000"),
        offset=ft.Offset(0, 4),
    )
    
    GLASS_BOX = {
        "bgcolor": ColorPalette.GLASS,
        "border": ft.border.all(1, ColorPalette.GLASS_BORDER),
        "border_radius": 15,
        "padding": 20,
    }
