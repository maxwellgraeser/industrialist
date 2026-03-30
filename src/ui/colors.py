"""Color constants."""

# Backgrounds
BG_MENU = (16, 12, 6)
BG_GAME = (20, 23, 26)

# UI
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
DARK_GRAY = (50, 50, 50)
LIGHT_GRAY = (180, 180, 180)
PANEL_BG = (40, 42, 48)
HUD_BG = (30, 32, 38)
BUTTON_BG = (60, 62, 68)
BUTTON_HOVER = (80, 82, 88)
BUTTON_DISABLED = (45, 45, 50)
BANNER_BG = (50, 40, 20)
GREEN = (100, 200, 100)
RED = (200, 80, 80)
GOLD = (220, 200, 100)

# Demand indicators
DEMAND_HIGH   = (220, 80,  80)   # red   — opportunity, low saturation
DEMAND_MEDIUM = (220, 180, 60)   # yellow — moderate
DEMAND_LOW    = (80,  140, 220)  # blue  — saturated

# Region colors (must match world_data Region.color_key / Region.name)
REGION_COLORS = {
    "Northeast": (51,  128, 255),
    "The South": (230, 128,  51),
    "Midwest":   (102, 204,  77),
    "The West":  (230, 204,  51),
    "Pacific":   (77,  204, 204),
}
