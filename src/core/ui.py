import pygame

from src.config import BASE_W, BASE_H, ASSETS
from src.items import ITEM_DEFS

def make_font(size, bold=False):
    preferred = ["Georgia", "Cambria", "Times New Roman", "DejaVu Serif", "serif"]
    for name in preferred:
        try:
            font = pygame.font.SysFont(name, size, bold=bold)
            if font:
                return font
        except Exception:
            continue
    return pygame.font.Font(None, size)

def draw_text(surface, text, font, color, pos, shadow=True, center=False, max_width=None):
    text = str(text)
    if max_width is None:
        if shadow:
            sh = font.render(text, True, (58, 38, 28))
            if center:
                surface.blit(sh, sh.get_rect(center=(pos[0] + 2, pos[1] + 2)))
            else:
                surface.blit(sh, (pos[0] + 2, pos[1] + 2))
        img = font.render(text, True, color)
        if center:
            surface.blit(img, img.get_rect(center=pos))
        else:
            surface.blit(img, pos)
        return
    words = text.split()
    line = ""
    y = pos[1]
    for word in words:
        trial = (line + " " + word).strip()
        if font.size(trial)[0] <= max_width:
            line = trial
        else:
            draw_text(surface, line, font, color, (pos[0], y), shadow=shadow)
            y += font.get_linesize()
            line = word
    if line:
        draw_text(surface, line, font, color, (pos[0], y), shadow=shadow)

def draw_panel(surface, rect, fill=(238, 204, 159), border=(92, 55, 31), radius=10, alpha=242):
    x, y, w, h = rect
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*fill, alpha), (0, 0, w, h), border_radius=radius)
    pygame.draw.rect(panel, (255, 238, 201, alpha), (5, 5, w - 10, h - 10), width=2, border_radius=max(3, radius - 4))
    pygame.draw.rect(panel, (*border, alpha), (0, 0, w, h), width=5, border_radius=radius)
    pygame.draw.rect(panel, (160, 100, 52, alpha), (7, 7, w - 14, h - 14), width=2, border_radius=max(3, radius - 5))
    surface.blit(panel, (x, y))

def draw_bar(surface, rect, value, max_value, color, back=(71, 45, 37)):
    x, y, w, h = rect
    pygame.draw.rect(surface, back, rect, border_radius=5)
    pct = max(0, min(1, value / max(1, max_value)))
    pygame.draw.rect(surface, color, (x + 2, y + 2, int((w - 4) * pct), h - 4), border_radius=4)
    pygame.draw.rect(surface, (85, 43, 28), rect, 3, border_radius=5)
    if pct > 0:
        hi = pygame.Surface((max(1, int((w - 4) * pct)), max(1, (h - 4) // 2)), pygame.SRCALPHA)
        hi.fill((255, 255, 255, 45))
        surface.blit(hi, (x + 2, y + 2))

def get_game_mouse(pos, win_size):
    win_w, win_h = win_size
    scale = min(win_w / BASE_W, win_h / BASE_H)
    sw, sh = int(BASE_W * scale), int(BASE_H * scale)
    ox, oy = (win_w - sw) // 2, (win_h - sh) // 2
    if pos[0] < ox or pos[1] < oy or pos[0] > ox + sw or pos[1] > oy + sh:
        return None
    return ((pos[0] - ox) / scale, (pos[1] - oy) / scale)

def get_safe_window_size():
    try:
        info = pygame.display.Info()
        desktop_w, desktop_h = int(info.current_w), int(info.current_h)
    except Exception:
        desktop_w, desktop_h = BASE_W, BASE_H
    if desktop_w <= 0 or desktop_h <= 0:
        desktop_w, desktop_h = BASE_W, BASE_H
    scale = min(1.0, (desktop_w * 0.92) / BASE_W, (desktop_h * 0.86) / BASE_H)
    return (max(640, int(BASE_W * scale)), max(360, int(BASE_H * scale)))

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

_ICON_CACHE = {}

def _load_item_icon(kind):
    if kind in _ICON_CACHE:
        return _ICON_CACHE[kind]
    rel = ITEM_DEFS.get(kind, {}).get("icon")
    img = None
    if rel:
        try:
            img = pygame.image.load(str(ASSETS / rel)).convert_alpha()
        except Exception:
            img = None
    _ICON_CACHE[kind] = img
    return img

def draw_item_icon(surface, kind, center, scale=1.0):
    cx, cy = int(center[0]), int(center[1])
    icon = _load_item_icon(kind)
    if icon:
        target = int(44 * scale)
        ratio = target / max(1, max(icon.get_width(), icon.get_height()))
        size = (max(1, int(icon.get_width() * ratio)), max(1, int(icon.get_height() * ratio)))
        img = pygame.transform.smoothscale(icon, size)
        surface.blit(img, img.get_rect(center=(cx, cy)))
        return
    if kind == "meat":
        r = int(14 * scale)
        pygame.draw.ellipse(surface, (95, 45, 30), (cx - r - 3, cy - r + 4, r * 2 + 6, r * 2 - 2))
        pygame.draw.ellipse(surface, (198, 64, 52), (cx - r, cy - r, r * 2, r * 2))
        pygame.draw.ellipse(surface, (255, 170, 118), (cx - 5, cy - 8, 10, 8))
    elif kind == "arrow":
        length = int(34 * scale)
        pygame.draw.line(surface, (82, 52, 30), (cx - length // 2, cy + 10), (cx + length // 2, cy - 10), max(3, int(4 * scale)))
        pygame.draw.line(surface, (235, 214, 158), (cx - length // 2, cy + 10), (cx + length // 2, cy - 10), max(1, int(2 * scale)))
    else:
        color = ITEM_DEFS.get(kind, {}).get("color", (230, 200, 140))
        pygame.draw.circle(surface, color, (cx, cy), int(14 * scale))
