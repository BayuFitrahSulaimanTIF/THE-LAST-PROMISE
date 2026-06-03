import math
import random

import pygame

from src.config import BASE_W, BASE_H, FPS, SAVE_FILE, ASSETS
from src.core.assets import AssetLoader
from src.core.storage import load_json, write_json
from src.core.ui import (
    clamp,
    draw_bar,
    draw_item_icon,
    draw_panel,
    draw_text,
    get_game_mouse,
    get_safe_window_size,
    make_font,
)
from src.entities import DropItem, Enemy, Player, Projectile, collides_obstacles
from src.items import CRYSTAL_ITEMS, ITEM_DEFS, WEAPON_LABELS
from src.localization import LANG_LABELS, LANG_NAMES, normalize_lang, tr, tr_item, tr_raw, tr_weapon
from src.world import MAP_INFO, MAP_ROUTE, NEXT_MAP, STORY

def make_motion_variant(frames, count=5, bob=3, rotate=True):
   
    if not frames:
        return []
    angles = [-1.2, 0.8, 1.2, -0.6, 0.0]
    offsets = [0, -bob, 0, bob, 1]
    result = []
    for i in range(count):
        src = frames[i % len(frames)]
        pad = 20
        frame = pygame.Surface((src.get_width() + pad * 2, src.get_height() + pad * 2), pygame.SRCALPHA)
        img = pygame.transform.rotozoom(src, angles[i % len(angles)] if rotate else 0, 1.0)
        frame.blit(img, img.get_rect(center=(frame.get_width() // 2, frame.get_height() // 2 + offsets[i % len(offsets)])))
        result.append(frame)
    return result

def short_item_label(label):
    return str(label).replace("Kristal ", "K. ").replace("Crystal", "Cryst.")

def draw_centered_label(surface, text, font, color, center, max_width):
    label = str(text)
    while font.size(label)[0] > max_width and len(label) > 3:
        label = label[:-2].rstrip() + "…"
    draw_text(surface, label, font, color, center, center=True, shadow=False)

def blit_cover(surface, image):
    if not image:
        surface.fill((15, 10, 12))
        return
    iw, ih = image.get_size()
    if iw <= 0 or ih <= 0:
        surface.fill((15, 10, 12))
        return
    scale = max(BASE_W / iw, BASE_H / ih)
    sw, sh = max(1, int(iw * scale)), max(1, int(ih * scale))
    img = pygame.transform.smoothscale(image, (sw, sh))
    surface.blit(img, ((BASE_W - sw) // 2, (BASE_H - sh) // 2))

def blit_scaled_center(surface, image, center, target_w=None, target_h=None, alpha=255):
    if not image:
        return
    iw, ih = image.get_size()
    if iw <= 0 or ih <= 0:
        return
    if target_w is None and target_h is None:
        target_w, target_h = iw, ih
    elif target_w is None:
        scale = target_h / ih
        target_w = int(iw * scale)
    elif target_h is None:
        scale = target_w / iw
        target_h = int(ih * scale)
    target_w, target_h = max(1, int(target_w)), max(1, int(target_h))
    img = pygame.transform.smoothscale(image, (target_w, target_h))
    if alpha < 255:
        img = img.copy()
        img.set_alpha(max(0, min(255, int(alpha))))
    surface.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))

class GameApp:
    def __init__(self):
       
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
        except Exception:
            pass
        pygame.init()
        pygame.display.set_caption("The Last Promise - RPG Semi Visual Novel")
        pygame.key.set_repeat(200, 45)
        self.assets = AssetLoader()
        self.canvas = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        self.windowed_size = get_safe_window_size()
        self.win = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.fonts = {
            "mini": make_font(15, True),
            "tiny": make_font(18, True),
            "small": make_font(24, True),
            "body": make_font(30, True),
            "title": make_font(44, True),
            "big": make_font(58, True),
        }
        self.settings = load_json(SAVE_FILE, {})
        self.lang = normalize_lang(self.settings.get("language", "id"))
        self.state = "menu"
        self.prev_state = "menu"
        self.post_vn_state = "game"
        self.message = ""
        self.message_timer = 0
        self.menu_buttons = {
            "new": pygame.Rect(126, 286, 350, 65),
            "continue": pygame.Rect(126, 360, 350, 65),
            "settings": pygame.Rect(126, 435, 350, 65),
            "exit": pygame.Rect(126, 510, 350, 65),
        }
        self.settings_panel_rect = pygame.Rect(462, 94, 748, 700)
        self.setting_buttons = {
            "lang": pygame.Rect(790, 350, 350, 58),
            "full": pygame.Rect(790, 455, 350, 58),
            "vol_minus": pygame.Rect(790, 565, 58, 58),
            "vol_plus": pygame.Rect(1082, 565, 58, 58),
            "save": pygame.Rect(652, 705, 230, 62),
            "back": pygame.Rect(905, 705, 230, 62),
        }
        self.menu_hover = None
        self.fullscreen = bool(self.settings.get("fullscreen", False))
        self.volume = int(self.settings.get("volume", 70))
        self.setup_audio()
        self.maps = {
            "desa": self.assets.image("maps/desa.png", alpha=False),
            "hutan": self.assets.image("maps/hutan.png", alpha=False),
            "sungai": self.assets.image("maps/sungai.png", alpha=False),
            "goa": self.assets.image("maps/goa.png", alpha=False),
        }
        self.loading_backgrounds = self.load_loading_backgrounds()
        self.loading_target = None
        self.loading_elapsed = 0.0
        self.loading_progress = 0.0
        self.loading_duration = 3.0
        self.loading_bg_index = 0
        self.loading_tip = "loading_tip_prepare"
        self.victory_assets = self.load_victory_assets()
        self.victory_elapsed = 0.0
        self.victory_duration = 10.0
        self.obstacles = self.build_obstacles()
        idle_sword = self.assets.sequence_auto("sprites/player", "idle_sword")
        idle_plain = self.assets.sequence_auto("sprites/player", "idle")
        hurt_sword = self.assets.sequence_auto("sprites/player", "hit_sword")
        walk_bow = self.assets.sequence_auto("sprites/player", "walk")
        run_bow = self.assets.sequence_auto("sprites/player", "run")
        attack_sword = self.assets.sequence_auto("sprites/player", "attack_sword")
        attack_bow = self.assets.sequence_auto("sprites/player", "attack_bow")
        dead_frames = self.assets.sequence_auto("sprites/player", "dead")
        sword_walk = make_motion_variant(idle_sword, count=5, bob=2, rotate=True) or idle_sword
        sword_run = make_motion_variant(idle_sword, count=5, bob=4, rotate=True) or sword_walk
        bow_idle = (walk_bow[:1] * 4) if walk_bow else idle_plain
        self.player_anims = {
            "idle": idle_sword,
            "idle_sword": idle_sword,
            "walk_sword": sword_walk,
            "run_sword": sword_run,
            "idle_bow": bow_idle,
            "walk_bow": walk_bow or bow_idle,
            "run_bow": run_bow or walk_bow or bow_idle,
            "attack_sword": attack_sword,
            "attack_bow": attack_bow,
            "hurt": hurt_sword,
            "dead": dead_frames,
        }
        self.slash_h_frames = self.assets.sequence_auto("effects", "slash_h")
        self.slash_v_frames = self.assets.sequence_auto("effects", "slash_v")
        self.slash_active = False           
        self.slash_elapsed = 0.0            
        self.slash_total_dur = 0.22         
        self.slash_direction = pygame.Vector2(1, 0)
        self.arrow_projectile_img = self.assets.image("effects/arrow_gold.png")
        self.monster_anims = self.load_monster_animations()
        self.player = Player(self.player_anims, 836, 575)
        self.day = "Hari Senin"
        self.game_minutes = 8 * 60 + 30
        self.time_accum = 0
        self.map_id = "desa"
        self.completed_maps = set()
        self.map_enemies = {}
        self.drops = []
        self.projectiles = []
        self.inventory_open = False
        self.clear_announced = set()
        self.attack_timer = 0
        self.slash_active = False
        self.slash_elapsed = 0.0
        self.last_dt = 0.016
        self.vn_queue = []
        self.vn_index = 0
        self.vn_visible_chars = 0
        self.vn_char_timer = 0
        self.show_help = True
        self.paused = False
        self.pause_hover = None
        self.pause_buttons = {
            "resume": pygame.Rect(0, 0, 0, 0),   
            "save_exit": pygame.Rect(0, 0, 0, 0),
        }
        self.play_seconds = 0
        self.load_settings_only()

    def load_loading_backgrounds(self):
        backgrounds = []
        bg_dir = ASSETS / "loading" / "backgrounds"
        if bg_dir.exists():
            files = sorted(list(bg_dir.glob("*.png")) + list(bg_dir.glob("*.jpg")) + list(bg_dir.glob("*.jpeg")))
            for file in files:
                rel = str(file.relative_to(ASSETS)).replace("\\", "/")
                backgrounds.append(self.assets.image(rel, alpha=False))
        if not backgrounds:
            backgrounds = [
                self.assets.image("ui/menu_reference.png", alpha=False),
                self.assets.image("maps/desa.png", alpha=False),
                self.assets.image("maps/hutan.png", alpha=False),
                self.assets.image("maps/sungai.png", alpha=False),
                self.assets.image("maps/goa.png", alpha=False),
            ]
        return backgrounds

    def load_victory_assets(self):
        return {
            "main": self.assets.image("victory/victory_main.png"),
            "plate": self.assets.image("victory/victory_plate.png"),
            "crown": self.assets.image("victory/crown.png"),
            "wing_left": self.assets.image("victory/wing_left.png"),
            "wing_right": self.assets.image("victory/wing_right.png"),
            "laurel_left": self.assets.image("victory/laurel_left.png"),
            "laurel_right": self.assets.image("victory/laurel_right.png"),
        }

    def setup_audio(self):
        self.audio_ready = False
        self.sfx = {}
        self.menu_backsound_path = ASSETS / "audio" / "weird-johnny-studio-hero-tale_D9MIjhP.mp3"
        self.ingame_backsound_path = ASSETS / "audio" / "dracin.mp3"
        self.backsound_path = self.menu_backsound_path
        self.loading_music_path = self.menu_backsound_path
        self.current_music = None
        self.backsound_playing = False
        self.loading_music_playing = False
        self.ingame_music_playing = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(buffer=512)
            try:
                pygame.mixer.set_num_channels(16)
            except Exception:
                pass
            self.audio_ready = True
            sound_files = {
                "sword": ASSETS / "audio" / "sword-slash-3.mp3",
                "bow": ASSETS / "audio" / "arrow-whizz-by-and-impact.mp3",
                "victory": ASSETS / "audio" / "victory-mlbb.mp3",
            }
            for name, file in sound_files.items():
                if file.exists():
                    self.sfx[name] = pygame.mixer.Sound(str(file))
            self.apply_audio_volume()
        except Exception:
            self.audio_ready = False
            self.sfx = {}

    def apply_audio_volume(self):
        if not getattr(self, "audio_ready", False):
            return
        try:
            volume = max(0.0, min(1.0, float(self.volume) / 100.0))
        except Exception:
            volume = 0.7
        for name, sound in getattr(self, "sfx", {}).items():
            multiplier = 0.9 if name == "victory" else 1.0
            sound.set_volume(volume * multiplier)
        try:
            pygame.mixer.music.set_volume(volume * 0.55)
        except Exception:
            pass

    def play_sfx(self, name):
        if not getattr(self, "audio_ready", False):
            return
        sound = self.sfx.get(name)
        if not sound:
            return
        try:
            sound.stop()
            sound.play()
        except Exception:
            pass

    def stop_sfx(self, name):
        if not getattr(self, "audio_ready", False):
            return
        sound = self.sfx.get(name)
        if not sound:
            return
        try:
            sound.stop()
        except Exception:
            pass

    def _set_music_flags(self, music_key=None):
        self.current_music = music_key
        self.backsound_playing = music_key == "menu"
        self.loading_music_playing = music_key == "menu"
        self.ingame_music_playing = music_key == "ingame"

    def play_music_track(self, music_key, path):
        if not getattr(self, "audio_ready", False) or not path.exists():
            return
        try:
            if self.current_music == music_key and pygame.mixer.music.get_busy():
                return
            pygame.mixer.music.load(str(path))
            self.apply_audio_volume()
            pygame.mixer.music.play(-1)
            self._set_music_flags(music_key)
        except Exception:
            self._set_music_flags(None)

    def play_backsound(self):
        self.play_music_track("menu", self.menu_backsound_path)

    def play_ingame_backsound(self):
        self.play_music_track("ingame", self.ingame_backsound_path)

    def stop_backsound(self):
        if not getattr(self, "audio_ready", False):
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self._set_music_flags(None)

    def play_loading_backsound(self):
        self.play_backsound()

    def stop_loading_backsound(self):
        if self.current_music == "menu":
            self.stop_backsound()

    def begin_loading(self, target="new_game"):
        self.prev_state = self.state
        self.state = "loading"
        self.loading_target = target
        self.loading_elapsed = 0.0
        self.loading_progress = 0.0
        self.loading_bg_index = random.randrange(len(self.loading_backgrounds)) if self.loading_backgrounds else 0
        self.loading_tip = random.choice([
            "loading_tip_gate",
            "loading_tip_monster",
            "loading_tip_maps",
            "loading_tip_weapon",
        ])
        self.play_loading_backsound()

    def update_loading(self, dt):
        self.loading_elapsed += dt
        raw = min(1.0, self.loading_elapsed / self.loading_duration)
        self.loading_progress = 1 - pow(1 - raw, 2.4)
        if raw >= 1.0:
            self.finish_loading()

    def finish_loading(self):
        target = self.loading_target
        self.loading_target = None
        self.loading_progress = 1.0
        self.stop_loading_backsound()
        if target == "new_game":
            self.begin_new_game_after_loading()
        else:
            self.state = "menu"

    def build_obstacles(self):
        masks = {}
        mask_dir = ASSETS / "collision_masks"
        for map_id in self.maps:
            mask_path = mask_dir / f"{map_id}_collision.png"
            if mask_path.exists():
                surf = pygame.image.load(str(mask_path)).convert_alpha()
                masks[map_id] = pygame.mask.from_surface(surf)
            else:
                masks[map_id] = None
        return masks

    def load_monster_animations(self):
        data = {}
        for name in ("goblin", "skeleton", "mushroom", "flying_eye"):
            data[name] = {
                "idle": self.assets.sequence_auto(f"sprites/monsters/{name}", "idle"),
                "run": self.assets.sequence_auto(f"sprites/monsters/{name}", "run"),
                "attack": self.assets.sequence_auto(f"sprites/monsters/{name}", "attack"),
                "hurt": self.assets.sequence_auto(f"sprites/monsters/{name}", "hurt"),
                "death": self.assets.sequence_auto(f"sprites/monsters/{name}", "death"),
            }
        return data

    def load_settings_only(self):
        data = load_json(SAVE_FILE, {})
        self.lang = normalize_lang(data.get("language", self.lang))
        self.volume = data.get("volume", self.volume)
        self.fullscreen = bool(data.get("fullscreen", self.fullscreen))
        self.apply_audio_volume()

    def apply_language(self, lang):
        self.lang = normalize_lang(lang)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            self.last_dt = dt
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.windowed_size = (max(640, event.w), max(360, event.h))
                    self.win = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F11:
                        self.toggle_fullscreen()
                    elif not self.handle_key(event.key):
                        running = False
                elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                    gm = get_game_mouse(event.pos, self.win.get_size())
                    if event.type == pygame.MOUSEMOTION:
                        self.handle_mouse_motion(gm)
                    elif event.button == 1:
                        self.handle_click(gm)
            self.update(dt)
            self.draw()
        pygame.quit()

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            if self.state == "game" and self.inventory_open:
                self.inventory_open = False
            elif self.state == "game" and self.paused:
                self.paused = False
            elif self.state == "game":
                self.toggle_pause()
            elif self.state == "vn":
                if self.post_vn_state == "victory":
                    self.finish_vn()
                else:
                    self.state = self.prev_state if self.prev_state else "menu"
            elif self.state == "loading":
                self.state = self.prev_state if self.prev_state else "menu"
                if self.state in ("menu", "settings"):
                    self.play_backsound()
                elif self.state in ("game", "vn"):
                    self.play_ingame_backsound()
                else:
                    self.stop_backsound()
            elif self.state == "settings":
                self.state = self.prev_state if self.prev_state else "menu"
            elif self.state == "victory":
                return True
            else:
                return False
            return True
        if self.state == "loading":
            return True
        if self.state == "game" and self.paused:
            return True
        if self.state == "menu":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_new_game()
            return True
        if self.state == "settings":
            if key in (pygame.K_LEFT, pygame.K_MINUS):
                self.volume = max(0, self.volume - 5)
                self.apply_audio_volume()
            elif key in (pygame.K_RIGHT, pygame.K_EQUALS, pygame.K_PLUS):
                self.volume = min(100, self.volume + 5)
                self.apply_audio_volume()
            elif key == pygame.K_TAB:
                self.cycle_language()
            elif key in (pygame.K_s, pygame.K_RETURN):
                self.save_settings()
            return True
        if self.state == "vn":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self.advance_vn()
            return True
        if self.state == "game":
            if key == pygame.K_F5:
                self.save_game()
            elif key == pygame.K_F9:
                self.load_game(start=True)
            elif key == pygame.K_SPACE:
                self.attack()
            elif key == pygame.K_e:
                self.interact()
            elif key == pygame.K_o:
                self.inventory_open = not self.inventory_open
            elif key == pygame.K_q:
                self.toggle_weapon()
            elif pygame.K_1 <= key <= pygame.K_9:
                self.player.selected_slot = key - pygame.K_1
                self.use_inventory_slot(self.player.selected_slot)
            elif key == pygame.K_h:
                self.show_help = not self.show_help
            return True
        return True

    def handle_mouse_motion(self, gm):
        self.menu_hover = None
        self.pause_hover = None
        if gm and self.state == "menu":
            p = pygame.Vector2(gm)
            for name, rect in self.menu_buttons.items():
                if rect.collidepoint(p):
                    self.menu_hover = name
                    break
        if gm and self.state == "game" and self.paused:
            p = pygame.Vector2(gm)
            for name, rect in self.pause_buttons.items():
                if rect.collidepoint(p):
                    self.pause_hover = name
                    break

    def handle_click(self, gm):
        if not gm:
            return
        p = pygame.Vector2(gm)
        if self.state == "loading":
            return
        if self.state == "game" and self.paused:
            if self.pause_buttons["resume"].collidepoint(p):
                self.paused = False
            elif self.pause_buttons["save_exit"].collidepoint(p):
                self.do_save_and_exit()
            return
        if self.state == "menu":
            if self.menu_buttons["new"].collidepoint(p):
                self.start_new_game()
            elif self.menu_buttons["continue"].collidepoint(p):
                self.load_game(start=True)
            elif self.menu_buttons["settings"].collidepoint(p):
                self.prev_state = "menu"
                self.state = "settings"
            elif self.menu_buttons["exit"].collidepoint(p):
                pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif self.state == "settings":
            if self.setting_buttons["save"].collidepoint(p):
                self.save_settings()
            elif self.setting_buttons["back"].collidepoint(p):
                self.state = self.prev_state if self.prev_state else "menu"
            elif self.setting_buttons["lang"].collidepoint(p):
                self.cycle_language()
            elif self.setting_buttons["full"].collidepoint(p):
                self.toggle_fullscreen()
            elif self.setting_buttons["vol_minus"].collidepoint(p):
                self.volume = max(0, self.volume - 10)
                self.apply_audio_volume()
            elif self.setting_buttons["vol_plus"].collidepoint(p):
                self.volume = min(100, self.volume + 10)
                self.apply_audio_volume()
        elif self.state == "vn":
            self.advance_vn()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.windowed_size = get_safe_window_size()
            self.win = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_hover = None

    def do_save_and_exit(self):
        self.save_game()
        self.paused = False
        self.inventory_open = False
        self.state = "menu"
        self.play_backsound()
        self.flash(tr(self.lang, "save_and_exit_confirm"))

    def cycle_language(self):
        i = LANG_NAMES.index(self.lang) if self.lang in LANG_NAMES else 0
        self.lang = LANG_NAMES[(i + 1) % len(LANG_NAMES)]

    def save_settings(self):
        data = load_json(SAVE_FILE, {})
        data["language"] = self.lang
        data["volume"] = self.volume
        data["fullscreen"] = self.fullscreen
        write_json(SAVE_FILE, data)
        self.apply_language(self.lang)
        self.apply_audio_volume()
        self.flash(tr(self.lang, "saved"))

    def start_new_game(self):
        self.begin_loading("new_game")

    def begin_new_game_after_loading(self):
        self.map_id = "desa"
        self.completed_maps = set()
        self.clear_announced = set()
        self.map_enemies = {}
        self.drops = []
        self.projectiles = []
        self.inventory_open = False
        self.paused = False
        self.victory_elapsed = 0.0
        self.play_seconds = 0
        self.player = Player(self.player_anims, *MAP_INFO["desa"]["entry"])
        self.game_minutes = 8 * 60 + 30
        self.spawn_map_enemies("desa", force=True)
        self.start_vn(STORY["intro"], post_state="game")

    def start_vn(self, queue, post_state="game"):
        self.prev_state = self.state
        self.post_vn_state = post_state
        self.state = "vn"
        self.vn_queue = [item.copy() for item in queue]
        self.vn_index = 0
        self.vn_visible_chars = 0
        self.vn_char_timer = 0

    def finish_vn(self):
        target = self.post_vn_state or "game"
        self.vn_queue = []
        self.vn_index = 0
        if target == "victory":
            self.start_victory_sequence()
        else:
            self.state = target

    def start_victory_sequence(self):
        self.prev_state = "game"
        self.post_vn_state = "game"
        self.state = "victory"
        self.victory_elapsed = 0.0
        self.inventory_open = False
        self.paused = False
        self.projectiles = []
        self.attack_timer = 0
        self.slash_active = False
        self.stop_backsound()
        self.play_sfx("victory")
        if self.map_id in self.map_enemies:
            self.map_enemies[self.map_id] = [e for e in self.map_enemies[self.map_id] if e.alive]

    def finish_victory_sequence(self):
        self.inventory_open = False
        self.paused = False
        self.projectiles = []
        self.slash_active = False
        self.message = ""
        self.message_timer = 0
        self.stop_sfx("victory")
        self.prev_state = "menu"
        self.state = "menu"
        self.play_backsound()

    def advance_vn(self):
        if not self.vn_queue:
            self.finish_vn()
            return
        text = tr_raw(self.lang, self.vn_queue[self.vn_index]["text"])
        if self.vn_visible_chars < len(text):
            self.vn_visible_chars = len(text)
            return
        self.vn_index += 1
        self.vn_visible_chars = 0
        self.vn_char_timer = 0
        if self.vn_index >= len(self.vn_queue):
            self.finish_vn()

    def random_spawn_point(self, map_id, avoid=None):
        info = MAP_INFO[map_id]
        area = info["spawn_rect"]
        obstacles = self.obstacles.get(map_id, [])
        for _ in range(600):
            x = random.randint(area.left, area.right)
            y = random.randint(area.top, area.bottom)
            rect = pygame.Rect(x - 12, y - 12, 24, 18)
            if collides_obstacles(rect, obstacles):
                continue
            if avoid and pygame.Vector2(x - avoid[0], y - avoid[1]).length() < 210:
                continue
            return x, y
        return area.centerx, area.centery

    def spawn_map_enemies(self, map_id, force=False):
        if not force and (map_id in self.map_enemies or map_id in self.completed_maps):
            return
        info = MAP_INFO[map_id]
        names = ["goblin", "skeleton", "mushroom", "flying_eye"]
        enemies = []
        for i in range(info["count"]):
            name = names[i % len(names)] if i < 4 else random.choice(names)
            x, y = self.random_spawn_point(map_id, avoid=info["entry"])
            enemy = Enemy(name, self.monster_anims[name], x, y, info["spawn_rect"])
            enemies.append(enemy)
        random.shuffle(enemies)
        self.map_enemies[map_id] = enemies

    def current_enemies(self):
        self.spawn_map_enemies(self.map_id)
        return self.map_enemies.get(self.map_id, [])

    def alive_enemies(self):
        return [e for e in self.current_enemies() if e.alive]

    def current_drops(self):
        return [d for d in self.drops if d.map_id == self.map_id and not d.remove]

    def add_inventory_item(self, kind):
        if kind not in ITEM_DEFS:
            return False
        self.player.inventory.append(kind)
        label = tr_item(self.lang, kind)
        if kind == "meat":
            self.flash(tr(self.lang, "meat_got"))
        elif kind == "arrow":
            self.flash(tr(self.lang, "arrow_got"))
        elif kind.startswith("crystal_"):
            self.flash(tr(self.lang, "crystal_got").format(item=label))
        else:
            self.flash(tr(self.lang, "item_got").format(item=label))
        return True

    def use_inventory_slot(self, index):
        if index < 0 or index >= len(self.player.inventory):
            return
        kind = self.player.inventory[index]
        if kind == "meat":
            if self.player.hp < self.player.max_hp:
                self.player.hp = min(self.player.max_hp, self.player.hp + ITEM_DEFS["meat"]["heal"])
                self.player.inventory.pop(index)
                self.player.selected_slot = min(self.player.selected_slot, max(0, len(self.player.inventory) - 1))
                self.flash(tr(self.lang, "meat_used"))
            else:
                self.flash(tr(self.lang, "hp_full"))
        elif kind == "arrow":
            self.player.weapon = "bow"
            self.player.set_visual_action("idle", restart=True)
            self.flash(tr(self.lang, "weapon_active").format(weapon=tr_weapon(self.lang, "bow")))
        elif kind.startswith("crystal_"):
            self.player.gold += ITEM_DEFS[kind].get("value", 25)
            self.player.inventory.pop(index)
            self.player.selected_slot = min(self.player.selected_slot, max(0, len(self.player.inventory) - 1))
            self.flash(tr(self.lang, "crystal_sold").format(item=tr_item(self.lang, kind)))

    def has_bow_item(self):
        return "arrow" in self.player.inventory

    def toggle_weapon(self):
        if self.player.weapon == "sword":
            if self.has_bow_item():
                self.player.weapon = "bow"
                self.player.set_visual_action("idle", restart=True)
                self.flash(tr(self.lang, "weapon_active").format(weapon=tr_weapon(self.lang, "bow")))
            else:
                self.flash(tr(self.lang, "no_arrow"))
        else:
            self.player.weapon = "sword"
            self.player.set_visual_action("idle", restart=True)
            self.flash(tr(self.lang, "weapon_active").format(weapon=tr_weapon(self.lang, "sword")))

    def drop_random_item(self, x, y):
        roll = random.random()
        if roll < 0.42:
            kind = "meat"
        elif roll < 0.62:
            kind = "arrow"
        else:
            kind = random.choice(CRYSTAL_ITEMS)
        self.drops.append(DropItem(kind, x, y, self.map_id))

    def update_item_pickups(self, dt):
        for drop in self.current_drops():
            drop.update(dt)
            if self.player.foot_rect().colliderect(drop.rect()):
                if self.add_inventory_item(drop.kind):
                    drop.remove = True
        self.drops = [d for d in self.drops if not d.remove]

    def map_cleared(self, map_id=None):
        map_id = map_id or self.map_id
        return map_id in self.completed_maps or not any(e.alive for e in self.map_enemies.get(map_id, []))

    def interact(self):
        if self.map_cleared() and NEXT_MAP[self.map_id] is not None:
            info = MAP_INFO[self.map_id]
            if self.player.foot_rect().colliderect(info["exit"]):
                self.go_next_map()
                return
        nearest = None
        dist = 9999
        for enemy in self.alive_enemies():
            d = pygame.Vector2(enemy.x - self.player.x, enemy.y - self.player.y).length()
            if d < dist:
                nearest, dist = enemy, d
        if nearest and dist < 155:
            self.flash(tr(self.lang, "near_monster"))
        else:
            self.flash(tr(self.lang, "follow_quest"))

    def face_direction(self, direction):
        if direction.length_squared() == 0:
            return
        self.player.facing = direction.normalize()
        if abs(self.player.facing.x) > 0.05:
            self.player.facing_left = self.player.facing.x > 0

    def nearest_enemy_vector(self, max_dist=9999):
        nearest = None
        nearest_vec = None
        nearest_dist = max_dist
        for enemy in self.alive_enemies():
            vec = pygame.Vector2(enemy.x - self.player.x, enemy.y - self.player.y)
            dist = vec.length()
            if dist < nearest_dist:
                nearest = enemy
                nearest_vec = vec
                nearest_dist = dist
        return nearest, nearest_vec, nearest_dist

    def reward_enemy_defeat(self, enemy):
        self.player.gold += random.randint(6, 13)
        self.player.wood += 1 if random.random() < 0.35 else 0
        self.drop_random_item(enemy.x, enemy.y)

    def attack(self):
        if self.attack_timer > 0:
            return
        if self.player.weapon == "bow" and not self.has_bow_item():
            self.player.weapon = "sword"
            self.player.set_visual_action("idle", restart=True)
        using_bow = self.player.weapon == "bow" and self.has_bow_item()
        target, target_vec, target_dist = self.nearest_enemy_vector(620 if using_bow else 160)
        if target_vec and target_vec.length_squared() > 0:
            self.face_direction(target_vec)
        if using_bow:
            self.play_sfx("bow")
            self.attack_timer = 0.42
            self.player.attack_lock = 0.28
            self.player.set_action("attack_bow", restart=True)
            direction = self.player.facing if self.player.facing.length_squared() else pygame.Vector2(1, 0)
            self.projectiles.append(Projectile(self.player.x, self.player.y - 54, direction, self.arrow_projectile_img))
            return

        self.play_sfx("sword")
        self.attack_timer = 0.26
        slash_dir = pygame.Vector2(self.player.facing)
        if slash_dir.length_squared() == 0:
            slash_dir = pygame.Vector2(1, 0)
        self.slash_direction = slash_dir.normalize()
        self.slash_active = False
        self.slash_elapsed = -0.05        
        self.player.attack_lock = 0.24
        self.player.set_action("attack_sword", restart=True)
        hit = False
        for enemy in self.alive_enemies():
            to_enemy = pygame.Vector2(enemy.x - self.player.x, enemy.y - self.player.y)
            d = to_enemy.length()
            if d < 136:
                direction_ok = True
                if self.player.facing.length_squared() and to_enemy.length_squared():
                    direction_ok = self.player.facing.dot(to_enemy.normalize()) > 0.05
                if direction_ok:
                    enemy.take_damage(38, to_enemy)
                    hit = True
                    if not enemy.alive:
                        self.reward_enemy_defeat(enemy)
        if hit:
            self.flash(tr(self.lang, "attack_hit"))

    def go_next_map(self):
        next_map = NEXT_MAP[self.map_id]
        if not next_map:
            return
        self.completed_maps.add(self.map_id)
        self.map_id = next_map
        self.player.x, self.player.y = MAP_INFO[next_map]["entry"]
        self.projectiles = []
        self.inventory_open = False
        self.spawn_map_enemies(next_map)
        if next_map in STORY:
            self.start_vn(STORY[next_map], post_state="game")
        else:
            self.flash(tr_raw(self.lang, MAP_INFO[next_map]["label"]))

    def save_game(self):
        enemy_state = {}
        for mid, enemies in self.map_enemies.items():
            alive = []
            for e in enemies:
                data = e.serialize()
                if data:
                    alive.append(data)
            enemy_state[mid] = alive
        data = {
            "player_name": self.player.name,
            "map": self.map_id,
            "x": int(self.player.x),
            "y": int(self.player.y),
            "hp": int(self.player.hp),
            "energy": int(self.player.energy),
            "gold": int(self.player.gold),
            "wood": int(self.player.wood),
            "weapon": self.player.weapon,
            "inventory": list(self.player.inventory),
            "drops": [d.serialize() for d in self.drops if not d.remove],
            "day": self.day,
            "time_minutes": int(self.game_minutes),
            "chapter": MAP_ROUTE.index(self.map_id) + 1,
            "chapter_label": MAP_INFO[self.map_id]["label"],
            "quest": MAP_INFO[self.map_id]["quest"],
            "completed_maps": sorted(self.completed_maps),
            "enemy_state": enemy_state,
            "language": self.lang,
            "volume": self.volume,
            "fullscreen": self.fullscreen,
            "play_seconds": int(self.play_seconds),
            "has_save": True,
        }
        write_json(SAVE_FILE, data)
        self.flash(tr(self.lang, "saved"))

    def load_game(self, start=False):
        data = load_json(SAVE_FILE, {})
        if not data.get("has_save"):
            self.flash(tr(self.lang, "no_save"))
            return
        self.map_id = data.get("map", "desa") if data.get("map", "desa") in MAP_INFO else "desa"
        self.player.x = data.get("x", MAP_INFO[self.map_id]["entry"][0])
        self.player.y = data.get("y", MAP_INFO[self.map_id]["entry"][1])
        self.player.hp = data.get("hp", self.player.max_hp)
        self.player.energy = data.get("energy", self.player.max_energy)
        self.player.gold = data.get("gold", 245)
        self.player.wood = data.get("wood", 12)
        inv = data.get("inventory", [])
        self.player.inventory = [kind for kind in inv if kind in ITEM_DEFS]
        self.player.weapon = data.get("weapon", "sword") if data.get("weapon", "sword") in ("sword", "bow") else "sword"
        if self.player.weapon == "bow" and not self.has_bow_item():
            self.player.weapon = "sword"
        self.drops = []
        for item in data.get("drops", []):
            if isinstance(item, dict) and item.get("kind") in ITEM_DEFS and item.get("map_id") in MAP_INFO:
                self.drops.append(DropItem(item.get("kind"), item.get("x", 0), item.get("y", 0), item.get("map_id")))
        self.projectiles = []
        self.inventory_open = False
        self.lang = normalize_lang(data.get("language", self.lang))
        self.volume = data.get("volume", self.volume)
        self.apply_audio_volume()
        self.completed_maps = set(data.get("completed_maps", []))
        self.clear_announced = set(self.completed_maps)
        self.game_minutes = data.get("time_minutes", 8 * 60 + 30)
        self.play_seconds = data.get("play_seconds", 0)
        self.map_enemies = {}
        enemy_state = data.get("enemy_state", {})
        if isinstance(enemy_state, dict):
            for mid, enemies in enemy_state.items():
                if mid not in MAP_INFO:
                    continue
                self.map_enemies[mid] = []
                for item in enemies:
                    name = item.get("name", "goblin")
                    if name not in self.monster_anims:
                        continue
                    e = Enemy(name, self.monster_anims[name], item.get("x", MAP_INFO[mid]["entry"][0]), item.get("y", MAP_INFO[mid]["entry"][1]), MAP_INFO[mid]["spawn_rect"])
                    e.hp = item.get("hp", e.max_hp)
                    self.map_enemies[mid].append(e)
        self.spawn_map_enemies(self.map_id)
        self.flash(tr(self.lang, "loaded"))
        if start:
            self.stop_backsound()
            self.state = "game"
            self.play_ingame_backsound()

    def current_time(self):
        h = (self.game_minutes // 60) % 24
        m = self.game_minutes % 60
        return f"{h:02d}:{m:02d}"

    def flash(self, msg):
        self.message = msg
        self.message_timer = 2.0

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt
        if self.state in ("menu", "settings", "loading"):
            self.play_backsound()
        elif self.state in ("game", "vn"):
            self.play_ingame_backsound()
        elif self.state == "victory":
            if self.current_music is not None:
                self.stop_backsound()
        else:
            self.stop_backsound()
        if self.state in ("menu", "settings"):
            return
        if self.state == "loading":
            self.update_loading(dt)
            return
        if self.state == "vn":
            self.vn_char_timer += dt * 46
            while self.vn_char_timer >= 1:
                self.vn_char_timer -= 1
                if self.vn_queue and self.vn_visible_chars < len(tr_raw(self.lang, self.vn_queue[self.vn_index]["text"])):
                    self.vn_visible_chars += 1
            return
        if self.state == "victory":
            self.victory_elapsed += dt
            if self.victory_elapsed >= self.victory_duration:
                self.finish_victory_sequence()
            return
        if self.state == "game":
            if self.paused:
                return
            self.play_seconds += dt
            if self.inventory_open:
                self.player.set_visual_action("idle")
                self.player.draw_y_offset = 0
                self.player.update_animation(dt * 0.4, speed=4)
                return
            keys = pygame.key.get_pressed()
            dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
            dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w])
            running_key = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            moving, running = self.player.move(dx, dy, dt, self.obstacles.get(self.map_id, []), running=running_key)
            if running:
                self.player.energy = max(0, self.player.energy - dt * 26)
            else:
                self.player.energy = min(self.player.max_energy, self.player.energy + dt * 14)
            if self.player.invuln > 0:
                self.player.invuln -= dt
            if self.player.attack_lock > 0:
                self.player.attack_lock -= dt
                self.player.update_animation(dt, speed=12, loop=False)
            elif self.player.hurt_lock > 0:
                self.player.hurt_lock -= dt
                self.player.update_animation(dt, speed=12, loop=False)
            else:
                self.player.set_visual_action("run" if running else ("walk" if moving else "idle"))
                self.player.update_animation(dt if moving else dt * 0.45, speed=12 if running else (8 if moving else 5))
            if self.attack_timer > 0:
                self.attack_timer -= dt
            if self.slash_elapsed < self.slash_total_dur:
                self.slash_elapsed += dt
                if self.slash_elapsed >= 0:
                    self.slash_active = True
                if self.slash_elapsed >= self.slash_total_dur:
                    self.slash_active = False
            self.time_accum += dt
            if self.time_accum > 3.8:
                self.game_minutes = (self.game_minutes + 5) % (24 * 60)
                self.time_accum = 0
            obstacles = self.obstacles.get(self.map_id, [])
            for enemy in self.current_enemies():
                enemy.update_ai(dt, self.player, obstacles)
            for projectile in self.projectiles:
                hit_enemy = projectile.update(dt, self.alive_enemies())
                if hit_enemy:
                    knock = pygame.Vector2(hit_enemy.x - self.player.x, hit_enemy.y - self.player.y)
                    hit_enemy.take_damage(30, knock)
                    if not hit_enemy.alive:
                        self.reward_enemy_defeat(hit_enemy)
            self.projectiles = [p for p in self.projectiles if not p.remove]
            self.map_enemies[self.map_id] = [e for e in self.current_enemies() if not e.remove]
            self.update_item_pickups(dt)
            if self.player.hp <= 0:
                self.player.hp = self.player.max_hp
                self.player.energy = self.player.max_energy
                self.player.x, self.player.y = MAP_INFO[self.map_id]["entry"]
                self.flash(tr(self.lang, "respawn"))
            self.check_clear_state()
            self.handle_portals()

    def check_clear_state(self):
        if not self.alive_enemies() and self.map_id not in self.completed_maps:
            self.completed_maps.add(self.map_id)
            next_map = NEXT_MAP[self.map_id]
            if self.map_id not in self.clear_announced:
                self.clear_announced.add(self.map_id)
                if next_map:
                    place = tr_raw(self.lang, MAP_INFO[next_map]["label"])
                    self.flash(tr(self.lang, "exit_open").format(place=place))
                else:
                    self.victory_elapsed = 0.0
                    self.start_vn(STORY["ending"], post_state="victory")
                    self.flash(tr(self.lang, "clear_final"))

    def handle_portals(self):
        next_map = NEXT_MAP[self.map_id]
        if not next_map:
            return
        exit_rect = MAP_INFO[self.map_id]["exit"]
        if self.player.foot_rect().colliderect(exit_rect):
            if self.map_id in self.completed_maps:
                self.go_next_map()
            else:
                self.flash(tr(self.lang, "locked"))
                if exit_rect.right >= BASE_W - 5:
                    self.player.x = clamp(exit_rect.left - 55, 42, BASE_W - 42)
                elif exit_rect.left <= 5:
                    self.player.x = clamp(exit_rect.right + 55, 42, BASE_W - 42)
                elif exit_rect.top <= 5:
                    self.player.y = clamp(exit_rect.bottom + 60, 130, BASE_H - 42)
                elif exit_rect.bottom >= BASE_H - 5:
                    self.player.y = clamp(exit_rect.top - 60, 130, BASE_H - 42)
                else:
                    away = pygame.Vector2(self.player.x - exit_rect.centerx, self.player.y - exit_rect.centery)
                    if away.length_squared() == 0:
                        away = pygame.Vector2(0, 1)
                    away = away.normalize()
                    self.player.x = clamp(self.player.x + away.x * 65, 42, BASE_W - 42)
                    self.player.y = clamp(self.player.y + away.y * 65, 130, BASE_H - 42)

    def draw(self):
        self.canvas.fill((0, 0, 0))
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "settings":
            self.draw_menu()
            self.draw_settings()
        elif self.state == "loading":
            self.draw_loading_screen()
        elif self.state == "victory":
            self.draw_world()
            self.draw_victory_overlay()
        else:
            self.draw_world()
            self.draw_hud()
            if self.inventory_open and self.state == "game" and not self.paused:
                self.draw_inventory_overlay()
            if self.state == "vn":
                self.draw_vn()
            if self.state == "game" and self.paused:
                self.draw_pause_menu()
        if self.message_timer > 0:
            self.draw_flash()
        self.present()

    def present(self):
        win_w, win_h = self.win.get_size()
        scale = min(win_w / BASE_W, win_h / BASE_H)
        sw, sh = int(BASE_W * scale), int(BASE_H * scale)
        ox, oy = (win_w - sw) // 2, (win_h - sh) // 2
        self.win.fill((17, 12, 13))
        scaled = pygame.transform.smoothscale(self.canvas, (sw, sh))
        self.win.blit(scaled, (ox, oy))
        pygame.display.flip()

    def draw_loading_screen(self):
        bg = None
        if self.loading_backgrounds:
            bg = self.loading_backgrounds[self.loading_bg_index % len(self.loading_backgrounds)]
        blit_cover(self.canvas, bg)
        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((12, 8, 10, 92))
        self.canvas.blit(dim, (0, 0))

        title_y = 155
        draw_text(self.canvas, "THE LAST PROMISE", self.fonts["big"], (255, 226, 167), (BASE_W // 2, title_y), center=True)
        draw_text(self.canvas, tr(self.lang, self.loading_tip), self.fonts["small"], (242, 220, 186), (BASE_W // 2, title_y + 62), center=True, shadow=True)

        progress = clamp(self.loading_progress, 0.0, 1.0)
        bar_w, bar_h = 760, 46
        bar_x = (BASE_W - bar_w) // 2
        bar_y = 704

        draw_panel(self.canvas, (bar_x - 24, bar_y - 18, bar_w + 48, bar_h + 42), fill=(66, 42, 31), border=(225, 171, 91), radius=14, alpha=236)
        pygame.draw.rect(self.canvas, (33, 23, 20), (bar_x, bar_y, bar_w, bar_h), border_radius=12)
        inner = pygame.Rect(bar_x + 7, bar_y + 7, bar_w - 14, bar_h - 14)
        pygame.draw.rect(self.canvas, (86, 52, 30), inner, border_radius=8)
        fill_w = max(0, int(inner.w * progress))
        if fill_w > 0:
            fill_rect = pygame.Rect(inner.x, inner.y, fill_w, inner.h)
            pygame.draw.rect(self.canvas, (218, 145, 38), fill_rect, border_radius=8)
            shine_h = max(4, inner.h // 3)
            pygame.draw.rect(self.canvas, (255, 213, 86), (inner.x + 4, inner.y + 5, max(1, fill_w - 8), shine_h), border_radius=6)
        pygame.draw.rect(self.canvas, (250, 220, 152), (bar_x, bar_y, bar_w, bar_h), 4, border_radius=12)

        frames = self.player_anims.get("run_sword") or self.player_anims.get("walk_sword") or self.player_anims.get("idle_sword") or []
        if frames:
            idx = int(pygame.time.get_ticks() / 110) % len(frames)
            char = frames[idx]
            target_h = 92
            scale = target_h / max(1, char.get_height())
            char = pygame.transform.smoothscale(char, (max(1, int(char.get_width() * scale)), target_h))
            char = pygame.transform.flip(char, True, False)
            cx = int(bar_x + progress * bar_w)
            cx = clamp(cx, bar_x + 24, bar_x + bar_w - 24)
            bob = int(math.sin(pygame.time.get_ticks() * 0.012) * 4)
            self.canvas.blit(char, char.get_rect(midbottom=(cx, bar_y - 8 + bob)))

        percent = int(progress * 100)
        draw_text(self.canvas, f"{percent}%", self.fonts["title"], (255, 235, 190), (BASE_W // 2, bar_y + 95), center=True, shadow=True)
        draw_text(self.canvas, tr(self.lang, "loading_resources"), self.fonts["tiny"], (220, 196, 160), (BASE_W // 2, bar_y + 145), center=True, shadow=False)

    def format_play_time(self, seconds):
        seconds = max(0, int(seconds or 0))
        h = seconds // 3600
        m = (seconds % 3600) // 60
        sec = seconds % 60
        return f"{h:02d}:{m:02d}:{sec:02d}"

    def draw_main_menu_language_overlays(self):
        button_specs = [
            ("new", "new_game", True),
            ("continue", "continue", False),
            ("settings", "settings", False),
            ("exit", "exit", False),
        ]
        for name, key, primary in button_specs:
            rect = self.menu_buttons[name]
            text_rect = pygame.Rect(rect.x + 102, rect.y + 11, rect.w - 118, rect.h - 22)
            fill = (207, 91, 13) if primary else (219, 191, 148)
            if self.menu_hover == name:
                fill = (231, 116, 20) if primary else (235, 209, 165)
            pygame.draw.rect(self.canvas, fill, text_rect, border_radius=7)
            draw_text(
                self.canvas,
                tr(self.lang, key),
                self.fonts["body"],
                (255, 246, 218) if primary else (58, 42, 30),
                text_rect.center,
                center=True,
                shadow=primary,
            )

        save_rect = pygame.Rect(122, 600, 354, 196)
        draw_panel(self.canvas, save_rect, fill=(224, 194, 143), border=(82, 48, 30), radius=10, alpha=244)
        pygame.draw.rect(self.canvas, (92, 92, 43), (save_rect.x + 12, save_rect.y + 10, save_rect.w - 24, 36), border_radius=7)
        draw_text(self.canvas, tr(self.lang, "save_slot"), self.fonts["tiny"], (255, 240, 208), (save_rect.x + 92, save_rect.y + 28), center=True)

        port = self.assets.image("portraits/ardan_hud.png")
        target = 102
        scale = target / max(1, max(port.get_width(), port.get_height()))
        port = pygame.transform.smoothscale(port, (max(1, int(port.get_width() * scale)), max(1, int(port.get_height() * scale))))
        portrait_box = pygame.Rect(save_rect.x + 24, save_rect.y + 58, 104, 104)
        pygame.draw.rect(self.canvas, (237, 210, 166), portrait_box, border_radius=8)
        pygame.draw.rect(self.canvas, (89, 52, 33), portrait_box, 4, border_radius=8)
        self.canvas.blit(port, port.get_rect(center=portrait_box.center))

        data = load_json(SAVE_FILE, {})
        if data.get("has_save"):
            chapter = int(data.get("chapter", 1) or 1)
            chapter_label = tr_raw(self.lang, data.get("chapter_label", MAP_INFO.get(data.get("map", "desa"), MAP_INFO["desa"])["label"]))
            play = self.format_play_time(data.get("play_seconds", 0))
            draw_text(self.canvas, f"{tr(self.lang, 'chapter')} {chapter}", self.fonts["small"], (61, 42, 30), (save_rect.x + 150, save_rect.y + 70), shadow=False)
            draw_text(self.canvas, chapter_label.title(), self.fonts["tiny"], (61, 42, 30), (save_rect.x + 150, save_rect.y + 102), shadow=False, max_width=185)
            draw_text(self.canvas, tr(self.lang, "play_time"), self.fonts["tiny"], (61, 42, 30), (save_rect.x + 150, save_rect.y + 138), shadow=False)
            draw_text(self.canvas, play, self.fonts["small"], (61, 42, 30), (save_rect.x + 150, save_rect.y + 166), shadow=False)
        else:
            draw_text(self.canvas, tr(self.lang, "no_save"), self.fonts["small"], (61, 42, 30), (save_rect.x + 258, save_rect.y + 112), center=True, shadow=False)
        tip_rect = pygame.Rect(1226, 686, 362, 166)
        draw_panel(self.canvas, tip_rect, fill=(93, 60, 42), border=(133, 78, 43), radius=9, alpha=238)
        draw_text(self.canvas, tr(self.lang, "tip"), self.fonts["small"], (255, 213, 135), (tip_rect.x + 86, tip_rect.y + 28), center=True)
        draw_text(self.canvas, tr(self.lang, "menu_tip_text"), self.fonts["tiny"], (255, 236, 204), (tip_rect.x + 32, tip_rect.y + 58), shadow=False, max_width=300)

    def draw_menu(self):
        bg = self.assets.image("ui/menu_reference.png", alpha=False)
        self.canvas.blit(bg, (0, 0))
        if self.menu_hover and self.menu_hover in self.menu_buttons:
            r = self.menu_buttons[self.menu_hover]
            overlay = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (255, 206, 69, 52), overlay.get_rect(), border_radius=10)
            pygame.draw.rect(overlay, (255, 238, 125, 150), overlay.get_rect(), width=4, border_radius=10)
            self.canvas.blit(overlay, r.topleft)
        self.draw_main_menu_language_overlays()
        
    def draw_settings(self):
        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((20, 10, 5, 155))
        self.canvas.blit(dim, (0, 0))

        panel = self.settings_panel_rect
        draw_panel(self.canvas, panel, fill=(234, 201, 154), border=(81, 48, 30), radius=18, alpha=250)
        draw_text(self.canvas, tr(self.lang, "settings_title"), self.fonts["big"], (74, 45, 26), (panel.centerx, panel.y + 92), center=True, shadow=False)
        draw_text(self.canvas, tr(self.lang, "settings_subtitle"), self.fonts["tiny"], (105, 65, 35), (panel.centerx, panel.y + 145), center=True, shadow=False)

        label_x = panel.x + 92
        draw_text(self.canvas, tr(self.lang, "language"), self.fonts["body"], (85, 50, 32), (label_x, 365), shadow=False)
        draw_panel(self.canvas, self.setting_buttons["lang"], fill=(215, 171, 102), border=(90, 55, 28), radius=8)
        draw_text(self.canvas, LANG_LABELS.get(self.lang, self.lang), self.fonts["small"], (70, 38, 20), self.setting_buttons["lang"].center, center=True)

        draw_text(self.canvas, tr(self.lang, "fullscreen"), self.fonts["body"], (85, 50, 32), (label_x, 470), shadow=False)
        draw_panel(self.canvas, self.setting_buttons["full"], fill=(215, 171, 102), border=(90, 55, 28), radius=8)
        draw_text(self.canvas, tr(self.lang, "on") if self.fullscreen else tr(self.lang, "off"), self.fonts["small"], (70, 38, 20), self.setting_buttons["full"].center, center=True)

        draw_text(self.canvas, tr(self.lang, "volume"), self.fonts["body"], (85, 50, 32), (label_x, 580), shadow=False)
        draw_panel(self.canvas, self.setting_buttons["vol_minus"], fill=(215, 171, 102), border=(90, 55, 28), radius=10)
        draw_panel(self.canvas, self.setting_buttons["vol_plus"], fill=(215, 171, 102), border=(90, 55, 28), radius=10)
        draw_text(self.canvas, "−", self.fonts["title"], (72, 39, 21), self.setting_buttons["vol_minus"].center, center=True)
        draw_text(self.canvas, "+", self.fonts["title"], (72, 39, 21), self.setting_buttons["vol_plus"].center, center=True)
        bar_rect = pygame.Rect(866, 584, 198, 22)
        pygame.draw.rect(self.canvas, (110, 64, 35), bar_rect, border_radius=9)
        pygame.draw.rect(self.canvas, (223, 158, 45), (bar_rect.x, bar_rect.y, int(bar_rect.w * self.volume / 100), bar_rect.h), border_radius=9)
        pygame.draw.rect(self.canvas, (84, 49, 26), bar_rect, 3, border_radius=9)
        draw_text(self.canvas, f"{self.volume}%", self.fonts["small"], (70, 38, 20), (panel.centerx, 640), center=True, shadow=False)

        draw_panel(self.canvas, self.setting_buttons["save"], fill=(221, 166, 79), border=(94, 49, 20), radius=10)
        draw_panel(self.canvas, self.setting_buttons["back"], fill=(221, 166, 79), border=(94, 49, 20), radius=10)
        draw_text(self.canvas, tr(self.lang, "save"), self.fonts["small"], (70, 38, 20), self.setting_buttons["save"].center, center=True)
        draw_text(self.canvas, tr(self.lang, "back"), self.fonts["small"], (70, 38, 20), self.setting_buttons["back"].center, center=True)


    def draw_pause_menu(self):
        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((10, 6, 4, 170))
        self.canvas.blit(dim, (0, 0))
        pw, ph = 560, 360
        px = (BASE_W - pw) // 2
        py = (BASE_H - ph) // 2
        draw_panel(self.canvas, (px, py, pw, ph), fill=(234, 201, 154), border=(81, 48, 30), radius=18, alpha=252)
        draw_text(self.canvas, tr(self.lang, "paused"), self.fonts["big"], (74, 45, 26), (BASE_W // 2, py + 72), center=True, shadow=False)
        pygame.draw.line(self.canvas, (140, 90, 50), (px + 40, py + 110), (px + pw - 40, py + 110), 2)
        btn_w, btn_h = 380, 68
        btn_x = (BASE_W - btn_w) // 2
        btn_resume_y = py + 140
        btn_exit_y = py + 232
        resume_rect = pygame.Rect(btn_x, btn_resume_y, btn_w, btn_h)
        exit_rect = pygame.Rect(btn_x, btn_exit_y, btn_w, btn_h)
        self.pause_buttons["resume"] = resume_rect
        self.pause_buttons["save_exit"] = exit_rect
        resume_fill = (255, 220, 120) if self.pause_hover == "resume" else (221, 166, 79)
        exit_fill = (255, 180, 120) if self.pause_hover == "save_exit" else (221, 166, 79)
        draw_panel(self.canvas, resume_rect, fill=resume_fill, border=(94, 49, 20), radius=12)
        draw_text(self.canvas, tr(self.lang, "resume"), self.fonts["body"], (70, 38, 20), resume_rect.center, center=True)
        draw_panel(self.canvas, exit_rect, fill=exit_fill, border=(140, 60, 20), radius=12)
        draw_text(self.canvas, tr(self.lang, "save_and_exit"), self.fonts["body"], (70, 38, 20), exit_rect.center, center=True)
        draw_text(self.canvas, "ESC: " + tr(self.lang, "resume"), self.fonts["tiny"], (130, 80, 40), (BASE_W // 2, py + ph - 36), center=True, shadow=False)

    def draw_world(self):
        self.canvas.blit(self.maps[self.map_id], (0, 0))
        if self.map_id in self.completed_maps and NEXT_MAP[self.map_id] is not None:
            self.draw_exit_marker()
        draw_order = [d for d in self.current_drops()] + [e for e in self.current_enemies() if not e.remove] + [self.player]
        draw_order.sort(key=lambda s: s.y)
        for sprite in draw_order:
            sprite.draw(self.canvas)
        for projectile in self.projectiles:
            projectile.draw(self.canvas)
        if self.slash_active and self.player.weapon != "bow":
            self.draw_slash()

    def draw_exit_marker(self):
        info = MAP_INFO[self.map_id]
        r = info["exit"]
        pulse = (math.sin(pygame.time.get_ticks() * 0.006) + 1) / 2
        alpha_glow = int(80 + pulse * 60)

        at_right  = r.right >= BASE_W - 10
        at_top    = r.top <= 5
        at_left   = r.left <= 5
        at_bottom = r.bottom >= BASE_H - 10

        hs = 32   
        ls = 56   

        if at_right:
            cx = BASE_W - 18
            cy = r.centery
            pts = [(cx, cy), (cx - ls, cy - hs), (cx - ls, cy + hs)]
            label_x = cx - ls - 14
            label_y = cy
            label_align = "right"
            gw, gh = ls + 60, r.h + 50
            glow_cx, glow_cy = cx - ls // 2, cy
        elif at_top and r.centerx > BASE_W * 0.6:
            cx = r.centerx
            cy = 18
            pts = [(cx + hs, cy), (cx - hs, cy + ls), (cx + hs * 2 + 4, cy + ls)]
            label_x = cx + hs
            label_y = cy + ls + 28
            label_align = "center"
            gw, gh = r.w + 50, ls + 60
            glow_cx, glow_cy = cx, cy + ls // 2
        elif at_top:
            cx = r.centerx
            cy = 18
            pts = [(cx, cy), (cx - hs, cy + ls), (cx + hs, cy + ls)]
            label_x = cx
            label_y = cy + ls + 28
            label_align = "center"
            gw, gh = r.w + 50, ls + 60
            glow_cx, glow_cy = cx, cy + ls // 2
        elif at_left:
            cx = 18
            cy = r.centery
            pts = [(cx, cy), (cx + ls, cy - hs), (cx + ls, cy + hs)]
            label_x = cx + ls + 14
            label_y = cy
            label_align = "left"
            gw, gh = ls + 60, r.h + 50
            glow_cx, glow_cy = cx + ls // 2, cy
        elif at_bottom:
            cx = r.centerx
            cy = BASE_H - 18
            pts = [(cx, cy), (cx - hs, cy - ls), (cx + hs, cy - ls)]
            label_x = cx
            label_y = cy - ls - 28
            label_align = "center"
            gw, gh = r.w + 50, ls + 60
            glow_cx, glow_cy = cx, cy - ls // 2
        else:
            cx = r.centerx
            cy = max(r.top + 18, 130)
            pts = [(cx, cy), (cx - hs, cy + ls), (cx + hs, cy + ls)]
            label_x = cx
            label_y = cy + ls + 14
            label_align = "center"
            gw, gh = r.w + 50, r.h + 50
            glow_cx, glow_cy = r.centerx, r.centery

        glow = pygame.Surface((max(gw, 10), max(gh, 10)), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 209, 95, alpha_glow), glow.get_rect())
        self.canvas.blit(glow, glow.get_rect(center=(glow_cx, glow_cy)))

        pygame.draw.polygon(self.canvas, (255, 231, 158), pts)
        pygame.draw.polygon(self.canvas, (105, 63, 31), pts, 3)

        text = tr_raw(self.lang, info["exit_prompt"])
        panel_w = 420
        if label_align == "right":
            px = label_x - panel_w
            py = label_y - 21
        elif label_align == "left":
            px = label_x
            py = label_y - 21
        else:
            px = label_x - panel_w // 2
            py = label_y - 10
        py = max(105, min(py, BASE_H - 50))
        px = max(5, min(px, BASE_W - panel_w - 5))
        draw_panel(self.canvas, (px, py, panel_w, 42), fill=(71, 49, 36), border=(104, 63, 34), radius=8, alpha=220)
        draw_text(self.canvas, text, self.fonts["tiny"], (255, 230, 170), (px + panel_w // 2, py + 21), center=True)

    def draw_slash(self):
        direction = self.slash_direction
        is_horizontal = abs(direction.x) >= abs(direction.y)

        frames = self.slash_h_frames if is_horizontal else self.slash_v_frames
        n = len(frames)
        if not frames or n == 0:
            return

        elapsed_clamped = max(0.0, min(self.slash_elapsed, self.slash_total_dur))
        progress = elapsed_clamped / max(0.001, self.slash_total_dur)
        frame_i = min(n - 1, int(progress * n))
        slash = frames[frame_i].copy()

        if is_horizontal:
            target_w = 160
            scale = target_w / max(1, slash.get_width())
            slash = pygame.transform.smoothscale(
                slash, (target_w, max(1, int(slash.get_height() * scale)))
            )
            if direction.x < 0:
                slash = pygame.transform.flip(slash, True, False)
        else:
            target_h = 160
            scale = target_h / max(1, slash.get_height())
            slash = pygame.transform.smoothscale(
                slash, (max(1, int(slash.get_width() * scale)), target_h)
            )
            if direction.y < 0:
                slash = pygame.transform.flip(slash, False, True)

        cx = int(self.player.x + direction.x * 62)
        cy = int(self.player.y - 38 + direction.y * 58)
        self.canvas.blit(slash, slash.get_rect(center=(cx, cy)))

    def draw_victory_overlay(self):
        t = max(0.0, self.victory_elapsed)
        fade = clamp(t / 0.85, 0.0, 1.0)
        ease = 1 - pow(1 - fade, 3)

        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((5, 3, 2, int(120 + 35 * fade)))
        self.canvas.blit(dim, (0, 0))

        center = pygame.Vector2(BASE_W // 2, 410)
        fx = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)

        for i in range(22):
            ang = t * 0.42 + i * math.tau / 22
            inner = center + pygame.Vector2(math.cos(ang), math.sin(ang)) * 120
            outer = center + pygame.Vector2(math.cos(ang), math.sin(ang)) * 760
            alpha = int((16 + 12 * math.sin(t * 2.0 + i)) * fade)
            pygame.draw.line(fx, (255, 210, 88, max(0, alpha)), inner, outer, 7)

        for i in range(44):
            x = (97 + i * 137) % BASE_W
            drift = math.sin(t * 1.4 + i * 1.7) * 24
            y = (BASE_H + 90 - ((t * 72 + i * 43) % (BASE_H + 180)))
            size = 2 + (i % 3)
            alpha = int((110 + 80 * math.sin(t * 3.0 + i)) * fade)
            pygame.draw.circle(fx, (255, 231, 150, max(45, alpha)), (int(x + drift), int(y)), size)
            if i % 4 == 0:
                pygame.draw.line(fx, (255, 255, 210, max(40, alpha)), (int(x + drift - 7), int(y)), (int(x + drift + 7), int(y)), 1)
                pygame.draw.line(fx, (255, 255, 210, max(40, alpha)), (int(x + drift), int(y - 7)), (int(x + drift), int(y + 7)), 1)
        self.canvas.blit(fx, (0, 0))

        main = self.victory_assets.get("main")
        pulse = 1.0 + math.sin(t * 4.2) * 0.025
        overshoot = 0.92 + 0.08 * ease
        target_w = 900 * overshoot * pulse
        bob = math.sin(t * 2.6) * 8
        blit_scaled_center(self.canvas, main, (BASE_W // 2, 388 + bob), target_w=target_w, alpha=255 * fade)

        if fade > 0.45:
            sweep = ((t * 360) % 1300) - 250
            shine = pygame.Surface((260, 720), pygame.SRCALPHA)
            pygame.draw.polygon(shine, (255, 255, 210, 44), [(80, 0), (150, 0), (250, 720), (180, 720)])
            shine = pygame.transform.rotate(shine, -16)
            self.canvas.blit(shine, (int(BASE_W // 2 - 560 + sweep), 68))

        remaining = max(0, math.ceil(self.victory_duration - t))
        panel = pygame.Rect(0, 0, 760, 72)
        panel.center = (BASE_W // 2, 800)
        draw_panel(self.canvas, panel, fill=(71, 49, 36), border=(225, 171, 91), radius=13, alpha=230)
        draw_text(
            self.canvas,
            tr(self.lang, "victory_return").format(seconds=remaining),
            self.fonts["small"],
            (255, 236, 204),
            panel.center,
            center=True,
            shadow=False,
        )

    def draw_hud(self):
        panel_fill = (239, 207, 166)
        border = (87, 53, 31)
        dark = (72, 42, 25)
        hud_rect = (18, 18, 392, 142)
        draw_panel(self.canvas, hud_rect, fill=panel_fill, border=border, radius=12, alpha=248)
        port = self.assets.image("portraits/ardan_hud.png")
        target = 86
        scale = target / max(1, max(port.get_width(), port.get_height()))
        port = pygame.transform.smoothscale(port, (max(1, int(port.get_width() * scale)), max(1, int(port.get_height() * scale))))
        pygame.draw.circle(self.canvas, (222, 190, 144), (78, 84), 49)
        self.canvas.blit(port, port.get_rect(center=(78, 84)))
        pygame.draw.circle(self.canvas, (84, 52, 35), (78, 84), 51, 4)

        draw_text(self.canvas, self.player.name, self.fonts["small"], dark, (145, 34), shadow=False)

        pygame.draw.polygon(self.canvas, (209, 45, 41), [(146, 72), (157, 61), (169, 72), (158, 89)])
        draw_bar(self.canvas, (184, 66, 185, 22), self.player.hp, self.player.max_hp, (221, 62, 52))
        draw_text(self.canvas, f"{int(self.player.hp)}/{self.player.max_hp}", self.fonts["mini"], (255, 245, 226), (276, 77), center=True)
        
        pygame.draw.polygon(self.canvas, (255, 192, 42), [(149, 104), (164, 104), (157, 123), (172, 123), (148, 148), (154, 127), (143, 127)])
        draw_bar(self.canvas, (184, 101, 185, 22), self.player.energy, self.player.max_energy, (52, 156, 221))
        draw_text(self.canvas, f"{int(self.player.energy)}/{self.player.max_energy}", self.fonts["mini"], (255, 245, 226), (276, 112), center=True)
        draw_text(self.canvas, f"{tr(self.lang, 'level')} {self.player.level}", self.fonts["tiny"], dark, (146, 128), shadow=False)

        res_rect = (668, 18, 338, 68)
        draw_panel(self.canvas, res_rect, fill=panel_fill, border=border, radius=11, alpha=248)
        pygame.draw.circle(self.canvas, (224, 165, 38), (711, 52), 19)
        pygame.draw.circle(self.canvas, (255, 216, 80), (711, 52), 13)
        draw_text(self.canvas, str(int(self.player.gold)), self.fonts["title"], dark, (758, 31), shadow=False)
        pygame.draw.line(self.canvas, (136, 94, 56), (842, 27), (842, 75), 2)
        pygame.draw.rect(self.canvas, (142, 80, 38), (887, 40, 34, 22), border_radius=8)
        pygame.draw.circle(self.canvas, (183, 111, 54), (889, 51), 11)
        draw_text(self.canvas, str(int(self.player.wood)), self.fonts["title"], dark, (941, 31), shadow=False)

        time_rect = (1394, 18, 258, 72)
        draw_panel(self.canvas, time_rect, fill=panel_fill, border=border, radius=10, alpha=248)
        sun_c = (1436, 54)
        pygame.draw.circle(self.canvas, (250, 181, 39), sun_c, 17)
        for a in range(0, 360, 45):
            x = sun_c[0] + math.cos(math.radians(a)) * 28
            y = sun_c[1] + math.sin(math.radians(a)) * 28
            pygame.draw.line(self.canvas, (250, 181, 39), sun_c, (x, y), 3)
        draw_text(self.canvas, tr_raw(self.lang, self.day), self.fonts["tiny"], dark, (1525, 35), center=True, shadow=False)
        draw_text(self.canvas, self.current_time(), self.fonts["title"], dark, (1525, 66), center=True, shadow=False)

        quest_text = tr_raw(self.lang, MAP_INFO[self.map_id]["quest"])
        if self.map_id in self.completed_maps and NEXT_MAP[self.map_id] is not None:
            quest_text = tr_raw(self.lang, MAP_INFO[self.map_id]["exit_prompt"])
        draw_panel(self.canvas, (16, 846, 455, 82), fill=panel_fill, border=border, radius=12, alpha=248)
        pygame.draw.circle(self.canvas, (250, 183, 44), (50, 887), 21)
        draw_text(self.canvas, "!", self.fonts["title"], (93, 50, 22), (50, 886), center=True)
        draw_text(self.canvas, f"{tr(self.lang, 'quest')}: {quest_text}", self.fonts["tiny"], dark, (84, 868), shadow=False, max_width=350)

        self.draw_quickbar()

        draw_panel(self.canvas, (610, 101, 452, 44), fill=(72, 56, 52), border=(101, 60, 28), radius=8, alpha=210)
        alive = len(self.alive_enemies())
        label = f"{tr_raw(self.lang, MAP_INFO[self.map_id]['label'])}  •  {tr(self.lang, 'monster')}: {alive}"
        draw_text(self.canvas, label, self.fonts["small"], (245, 220, 165), (836, 122), center=True)
        if self.show_help:
            draw_panel(self.canvas, (515, 913, 642, 26), fill=(49, 35, 28), border=(101, 60, 28), radius=5, alpha=190)

    def draw_quickbar(self):
        inv = self.player.inventory
        slot = 62
        gap = 8
        panel_w = 9 * slot + 8 * gap + 28
        panel_x = (BASE_W - panel_w) // 2
        panel_y = 817
        draw_panel(self.canvas, (panel_x, panel_y, panel_w, 100), fill=(239, 207, 166), border=(87, 53, 31), radius=10, alpha=248)
        for i in range(9):
            x = panel_x + 14 + i * (slot + gap)
            y = panel_y + 16
            selected = i == self.player.selected_slot
            fill = (255, 232, 191) if selected else (246, 219, 184)
            pygame.draw.rect(self.canvas, fill, (x, y, slot, slot), border_radius=8)
            pygame.draw.rect(self.canvas, (255, 239, 170) if selected else (115, 72, 42), (x, y, slot, slot), 4, border_radius=8)
            show_plus = len(inv) > 9 and i == 8
            if show_plus:
                draw_text(self.canvas, "+", self.fonts["title"], (78, 47, 26), (x + slot // 2, y + slot // 2), center=True, shadow=False)
            elif i < len(inv):
                draw_item_icon(self.canvas, inv[i], (x + slot // 2, y + slot // 2 - 2), scale=0.95)
            pygame.draw.rect(self.canvas, (72, 42, 25), (x + 20, y + slot - 4, 23, 22), border_radius=3)
            draw_text(self.canvas, str(i + 1), self.fonts["tiny"], (255, 242, 214), (x + 31, y + slot + 7), center=True, shadow=False)
        weapon = tr_weapon(self.lang, self.player.weapon)
        if self.player.weapon == "bow" and not self.has_bow_item():
            weapon = tr_weapon(self.lang, "sword")
            self.player.weapon = "sword"
        draw_panel(self.canvas, (1228, 856, 190, 50), fill=(72, 56, 52), border=(101, 60, 28), radius=8, alpha=220)
        draw_text(self.canvas, f"{tr(self.lang, 'weapon')}: {weapon}", self.fonts["tiny"], (255, 230, 170), (1323, 882), center=True, shadow=False)

    def draw_inventory_overlay(self):
        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 96))
        self.canvas.blit(dim, (0, 0))
        rect = pygame.Rect(330, 145, 1012, 628)
        draw_panel(self.canvas, rect, fill=(236, 204, 160), border=(80, 50, 31), radius=16, alpha=252)
        draw_text(self.canvas, tr(self.lang, "inventory"), self.fonts["big"], (74, 45, 26), (rect.centerx, rect.y + 64), center=True, shadow=False)
        draw_text(
            self.canvas,
            tr(self.lang, "inventory_hint"),
            self.fonts["tiny"],
            (91, 57, 32),
            (rect.centerx, rect.y + 108),
            center=True,
            shadow=False,
        )

        inv = self.player.inventory
        cols = 6
        slot = 74
        gap_x = 76
        gap_y = 58
        total_w = cols * slot + (cols - 1) * gap_x
        start_x = rect.centerx - total_w // 2
        start_y = rect.y + 165
        max_show = min(len(inv), 18)
        label_font = self.fonts["mini"]

        for idx in range(max_show):
            col = idx % cols
            row = idx // cols
            x = start_x + col * (slot + gap_x)
            y = start_y + row * (slot + gap_y)
            pygame.draw.rect(self.canvas, (246, 219, 184), (x, y, slot, slot), border_radius=9)
            pygame.draw.rect(self.canvas, (115, 72, 42), (x, y, slot, slot), 4, border_radius=9)
            draw_item_icon(self.canvas, inv[idx], (x + slot // 2, y + slot // 2 - 2), scale=0.98)
            label = short_item_label(tr_item(self.lang, inv[idx]))
            draw_centered_label(self.canvas, label, label_font, (75, 44, 25), (x + slot // 2, y + slot + 18), 128)
            draw_text(self.canvas, str(idx + 1), label_font, (118, 76, 43), (x + slot // 2, y - 12), center=True, shadow=False)

        if len(inv) > max_show:
            draw_text(self.canvas, tr(self.lang, "more_items").format(count=len(inv) - max_show), self.fonts["body"], (74, 45, 26), (rect.centerx, rect.bottom - 58), center=True, shadow=False)
        if not inv:
            draw_text(
                self.canvas,
                tr(self.lang, "inventory_empty"),
                self.fonts["body"],
                (74, 45, 26),
                rect.center,
                center=True,
                shadow=False,
            )

    def draw_vn(self):
        dim = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 88))
        self.canvas.blit(dim, (0, 0))
        if not self.vn_queue:
            return
        item = self.vn_queue[self.vn_index]
        side = item.get("side", "left")
        portrait_name = item.get("portrait", "ardan")
        portrait = self.assets.image(f"portraits/{portrait_name}.png")
        target_h = 520
        scale = target_h / max(1, portrait.get_height())
        portrait = pygame.transform.smoothscale(portrait, (int(portrait.get_width() * scale), target_h))
        if side == "left":
            self.canvas.blit(portrait, (36, BASE_H - target_h - 55))
        else:
            portrait = pygame.transform.flip(portrait, True, False)
            self.canvas.blit(portrait, (BASE_W - portrait.get_width() - 36, BASE_H - target_h - 55))
        draw_panel(self.canvas, (78, 650, 1518, 245), fill=(236, 202, 157), border=(76, 47, 31), radius=15, alpha=248)
        draw_panel(self.canvas, (130, 618, 335, 72), fill=(111, 68, 41), border=(53, 34, 25), radius=12, alpha=252)
        draw_text(self.canvas, tr_raw(self.lang, item.get("speaker", "")), self.fonts["title"], (255, 226, 170), (298, 655), center=True)
        full_text = tr_raw(self.lang, item["text"])
        visible = full_text[:self.vn_visible_chars]
        draw_text(self.canvas, visible, self.fonts["body"], (58, 37, 25), (150, 715), shadow=False, max_width=1355)
        draw_text(self.canvas, tr(self.lang, "press"), self.fonts["small"], (102, 63, 35), (1410, 860), center=True, shadow=False)

    def draw_flash(self):
        alpha = int(220 * min(1, self.message_timer))
        text = self.message
        font = self.fonts["body"]
        w, h = font.size(text)
        rect = pygame.Rect(0, 0, w + 60, h + 34)
        rect.center = (BASE_W // 2, 180)
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (57, 35, 24, alpha), s.get_rect(), border_radius=12)
        pygame.draw.rect(s, (225, 171, 91, alpha), s.get_rect(), 3, border_radius=12)
        self.canvas.blit(s, rect)
        draw_text(self.canvas, text, font, (255, 235, 194), rect.center, center=True)

def main():
    app = GameApp()
    app.run()
