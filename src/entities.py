import math
import random

import pygame

from src.config import BASE_W, BASE_H
from src.items import ITEM_DEFS
from src.core.animation import AnimatedSprite
from src.core.oop import AbstractGameObject, EnergyMixin, HealthMixin, InventoryMixin
from src.core.ui import clamp, draw_bar, draw_item_icon


def collides_obstacles(rect, obstacles):
    
    if obstacles is None:
        return False
    if isinstance(obstacles, pygame.mask.Mask):
        x1 = max(0, rect.left)
        y1 = max(0, rect.top)
        x2 = min(obstacles.get_size()[0], rect.right)
        y2 = min(obstacles.get_size()[1], rect.bottom)
        for px in range(x1, x2, 4):
            for py in range(y1, y2, 4):
                if obstacles.get_at((px, py)):
                    return True
        return False
    for obs in obstacles:
        if rect.colliderect(obs):
            return True
    return False


class Enemy(HealthMixin, AnimatedSprite):
    STATS = {
        "goblin": {"hp": 80, "speed": 92, "damage": 7, "height": 72, "flying": False},
        "skeleton": {"hp": 135, "speed": 72, "damage": 11, "height": 100, "flying": False},
        "mushroom": {"hp": 100, "speed": 55, "damage": 8, "height": 82, "flying": False},
        "flying_eye": {"hp": 70, "speed": 105, "damage": 6, "height": 78, "flying": True},
    }

    def __init__(self, name, animations, x, y, spawn_rect):
        stats = self.STATS.get(name, self.STATS["goblin"])
        super().__init__(animations, x, y, stats["height"], flip=name in ("skeleton", "mushroom"))
        self.init_health(stats["hp"])
        if "death" in self.raw_animations:
            death_frames = []
            death_h = max(34, int(stats["height"] * 0.64))
            for img in self.raw_animations["death"]:
                scale = death_h / max(1, img.get_height())
                death_frames.append(pygame.transform.smoothscale(img, (max(1, int(img.get_width() * scale)), death_h)))
            self.animations["death"] = death_frames or self.animations.get("idle", [])
        self.name = name
        self.speed_px = stats["speed"]
        self.damage = stats["damage"]
        self.can_fly = bool(stats.get("flying", False))
        self.spawn_rect = spawn_rect.copy()
        self.target = pygame.Vector2(x, y)
        self.attack_cooldown = random.random() * 0.8
        self.hurt_timer = 0.0
        self.death_timer = 0.0
        self.remove = False
        self.pick_wander_target()

    def pick_wander_target(self):
        self.target.x = random.randint(self.spawn_rect.left, self.spawn_rect.right)
        self.target.y = random.randint(self.spawn_rect.top, self.spawn_rect.bottom)

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount, knock_vec):
        if not self.alive:
            return
        self.hp = self.hp - amount
        if knock_vec.length_squared() > 0:
            knock_vec = knock_vec.normalize()
            self.x += knock_vec.x * 22
            self.y += knock_vec.y * 12
        if self.hp <= 0:
            self.hp = 0
            self.set_action("death", restart=True)
            self.death_timer = 0.95
        else:
            self.hurt_timer = 0.22
            self.set_action("hurt", restart=True)

    def move_axis(self, vx, vy, dt, obstacles):
        oldx, oldy = self.x, self.y
        self.x += vx * dt
        self.x = clamp(self.x, 48, BASE_W - 48)
        if collides_obstacles(self.foot_rect(), obstacles):
            self.x = oldx
            self.pick_wander_target()
        self.y += vy * dt
        self.y = clamp(self.y, 120, BASE_H - 60)
        if collides_obstacles(self.foot_rect(), obstacles):
            self.y = oldy
            self.pick_wander_target()

    def update(self, dt):
        self.update_animation(dt)

    def update_ai(self, dt, player, obstacles):
        if self.hp <= 0:
            self.update_animation(dt, speed=9, loop=False)
            self.death_timer -= dt
            if self.death_timer <= 0:
                self.remove = True
            return
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt
        if self.hurt_timer > 0:
            self.hurt_timer -= dt
            self.update_animation(dt, speed=12, loop=False)
            return
        dist = pygame.Vector2(player.x - self.x, player.y - self.y)
        length = dist.length()
        vx = vy = 0
        if length < 430:
            if length > 56:
                direction = dist.normalize()
                vx = direction.x * self.speed_px * 1.25
                vy = direction.y * self.speed_px * 1.25
                self.set_action("run")
            else:
                self.set_action("attack")
                self.update_animation(dt, speed=11)
                if self.attack_cooldown <= 0:
                    player.take_damage(self.damage)
                    self.attack_cooldown = 1.1
                return
        else:
            to_target = self.target - pygame.Vector2(self.x, self.y)
            if to_target.length() < 35 or random.random() < dt * 0.18:
                self.pick_wander_target()
                to_target = self.target - pygame.Vector2(self.x, self.y)
            if to_target.length_squared() > 0:
                direction = to_target.normalize()
                vx = direction.x * self.speed_px * 0.62
                vy = direction.y * self.speed_px * 0.62
                self.set_action("run")
            else:
                self.set_action("idle")
        if abs(vx) > 4:
            self.facing_left = vx < 0
        self.move_axis(vx, vy, dt, obstacles)
        self.update_animation(dt, speed=8 if self.action != "attack" else 11)

    def draw(self, surface):
        if self.remove:
            return
        super().draw(surface)
        if self.alive and self.hp < self.max_hp:
            x = int(self.x - 34)
            y = int(self.y - self.image.get_height() - 12)
            draw_bar(surface, (x, y, 68, 8), self.hp, self.max_hp, (207, 52, 45))

    def serialize(self):
        if not self.alive:
            return None
        return {"name": self.name, "x": int(self.x), "y": int(self.y), "hp": int(self.hp), "max_hp": int(self.max_hp)}


class Player(HealthMixin, EnergyMixin, InventoryMixin, AnimatedSprite):
    def __init__(self, animations, x, y):
        super().__init__(animations, x, y, 74)
        self.init_health(180)
        self.init_energy(120)
        self.init_inventory()
        self.level = 7
        self.gold = 245
        self.wood = 12
        self.name = "Ardan"
        self.base_speed = 170
        self.run_speed = 285
        self.facing = pygame.Vector2(1, 0)
        self.invuln = 0
        self.attack_lock = 0
        self.hurt_lock = 0
        self.walk_phase = 0.0
        self.draw_y_offset = 0
        self.selected_slot = 0
        self.weapon = "sword"
        self.set_action(self.visual_action("idle"), restart=True)

    def visual_action(self, base):
        
        weapon = "bow" if self.weapon == "bow" else "sword"
        candidates = [f"{base}_{weapon}", base]
        if weapon == "sword":
            candidates.append(f"{base}_bow")
        else:
            candidates.append(f"{base}_sword")
        candidates.append("idle")
        for action in candidates:
            if action in self.animations:
                return action
        return "idle"

    def set_visual_action(self, base, restart=False):
        self.set_action(self.visual_action(base), restart=restart)

    def take_damage(self, amount):
        if self.invuln > 0:
            return
        self.hp = self.hp - amount
        self.invuln = 0.85
        self.hurt_lock = 0.24
        self.set_action("hurt", restart=True)

    def move(self, dx, dy, dt, obstacles, running=False):
        vec = pygame.Vector2(dx, dy)
        if vec.length_squared() > 0:
            vec = vec.normalize()
            self.facing = vec
            if abs(vec.x) > 0.05:
                self.facing_left = vec.x > 0
        can_run = running and self.energy > 2 and vec.length_squared() > 0
        speed = self.run_speed if can_run else self.base_speed
        oldx, oldy = self.x, self.y
        self.x += vec.x * speed * dt
        self.x = clamp(self.x, 42, BASE_W - 42)
        if collides_obstacles(self.foot_rect(), obstacles):
            self.x = oldx
        self.y += vec.y * speed * dt
        self.y = clamp(self.y, 115, BASE_H - 42)
        if collides_obstacles(self.foot_rect(), obstacles):
            self.y = oldy
        moving = vec.length_squared() > 0
        if moving:
            self.set_visual_action("run" if can_run else "walk")
            self.walk_phase += dt * (14 if can_run else 9)
            self.draw_y_offset = int(math.sin(self.walk_phase * math.tau) * (3 if can_run else 2))
        else:
            self.set_visual_action("idle")
            self.draw_y_offset = 0
        return moving, can_run

    def update(self, dt):
        self.update_animation(dt)


class DropItem(AbstractGameObject):
    def __init__(self, kind, x, y, map_id):
        super().__init__(x, y)
        self.kind = kind if kind in ITEM_DEFS else "meat"
        self.map_id = map_id
        self.bob = random.random() * math.tau
        self.remove = False

    def rect(self):
        return pygame.Rect(int(self.x - 22), int(self.y - 26), 44, 36)

    def update(self, dt):
        self.bob += dt * 4.0

    def draw(self, surface, font=None):
        cy = int(self.y - 18 + math.sin(self.bob) * 4)
        cx = int(self.x)
        shadow = pygame.Surface((40, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
        surface.blit(shadow, shadow.get_rect(center=(cx, int(self.y - 3))))
        draw_item_icon(surface, self.kind, (cx, cy), scale=1.12)

    def serialize(self):
        return {"kind": self.kind, "x": int(self.x), "y": int(self.y), "map_id": self.map_id}


class Projectile(AbstractGameObject):
    def __init__(self, x, y, direction, image=None):
        super().__init__(x, y)
        d = pygame.Vector2(direction)
        if d.length_squared() == 0:
            d = pygame.Vector2(1, 0)
        self.pos = pygame.Vector2(self.x, self.y)
        self.vel = d.normalize() * 640
        self.life = 0.85
        self.remove = False
        self.image = image

    def update(self, dt, enemies):
        if self.remove:
            return None
        self.pos += self.vel * dt
        self.x, self.y = self.pos.x, self.pos.y
        self.life -= dt
        hit_enemy = None
        point = pygame.Rect(int(self.pos.x - 8), int(self.pos.y - 8), 16, 16)
        for enemy in enemies:
            if enemy.alive and point.colliderect(enemy.hitbox()):
                hit_enemy = enemy
                self.remove = True
                break
        if self.life <= 0 or not (0 <= self.pos.x <= BASE_W and 0 <= self.pos.y <= BASE_H):
            self.remove = True
        return hit_enemy

    def draw(self, surface):
        angle = math.atan2(self.vel.y, self.vel.x)
        if self.image:
            target_w = 105
            scale = target_w / max(1, self.image.get_width())
            img = pygame.transform.smoothscale(self.image, (target_w, max(1, int(self.image.get_height() * scale))))
            img = pygame.transform.rotozoom(img, -math.degrees(angle), 1.0)
            surface.blit(img, img.get_rect(center=(int(self.pos.x), int(self.pos.y))))
            return
        tip = self.pos + pygame.Vector2(math.cos(angle), math.sin(angle)) * 22
        tail = self.pos - pygame.Vector2(math.cos(angle), math.sin(angle)) * 18
        pygame.draw.line(surface, (90, 52, 28), tail, tip, 5)
        pygame.draw.line(surface, (238, 219, 165), tail, tip, 2)
        left = tip - pygame.Vector2(math.cos(angle - 0.45), math.sin(angle - 0.45)) * 13
        right = tip - pygame.Vector2(math.cos(angle + 0.45), math.sin(angle + 0.45)) * 13
        pygame.draw.polygon(surface, (225, 225, 210), [tip, left, right])
        pygame.draw.polygon(surface, (80, 50, 34), [tip, left, right], 2)
