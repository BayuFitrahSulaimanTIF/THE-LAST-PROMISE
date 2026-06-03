import pygame

from src.core.oop import AbstractGameObject

class AnimatedSprite(AbstractGameObject):
    def __init__(self, animations, x, y, target_h, flip=False):
        super().__init__(x, y)
        self.raw_animations = {k: v[:] for k, v in animations.items() if v}
        if "idle" not in self.raw_animations:
            any_frames = next(iter(self.raw_animations.values())) if self.raw_animations else [pygame.Surface((1, 1), pygame.SRCALPHA)]
            self.raw_animations["idle"] = any_frames
        self.animations = {}
        self.target_h = target_h
        self.flip = flip
        self.set_scale(target_h)
        self.frame = 0
        self.timer = 0.0
        self.anim_speed = 8.0
        self.action = "idle"
        self.facing_left = flip

    def set_scale(self, target_h):
        self.animations = {}
        for action, frames in self.raw_animations.items():
            scaled_frames = []
            for img in frames:
                scale = target_h / max(1, img.get_height())
                size = (max(1, int(img.get_width() * scale)), target_h)
                scaled_frames.append(pygame.transform.smoothscale(img, size))
            self.animations[action] = scaled_frames

    def set_action(self, action, restart=False):
        if action not in self.animations:
            action = "idle"
        if self.action != action or restart:
            self.action = action
            self.frame = 0
            self.timer = 0.0

    def update_animation(self, dt, speed=None, loop=True):
        frames = self.animations.get(self.action) or self.animations["idle"]
        self.timer += dt * (speed if speed is not None else self.anim_speed)
        if self.timer >= 1:
            steps = int(self.timer)
            self.timer -= steps
            self.frame += steps
            if loop:
                self.frame %= max(1, len(frames))
            else:
                self.frame = min(self.frame, len(frames) - 1)

    def update(self, dt):
        self.update_animation(dt)

    @property
    def image(self):
        frames = self.animations.get(self.action) or self.animations["idle"]
        img = frames[self.frame % len(frames)]
        if self.facing_left:
            img = pygame.transform.flip(img, True, False)
        return img

    def draw(self, surface):
        img = self.image
        offset_y = int(getattr(self, "draw_y_offset", 0))
        rect = img.get_rect(midbottom=(int(self.x), int(self.y + offset_y)))
        shadow = pygame.Surface((max(18, rect.w // 2), 14), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
        surface.blit(shadow, shadow.get_rect(center=(int(self.x), int(self.y - 6))))
        surface.blit(img, rect)

    def foot_rect(self):
        img = self.image
        return pygame.Rect(int(self.x - img.get_width() * 0.18), int(self.y - 14), max(12, int(img.get_width() * 0.36)), 14)

    def hitbox(self):
        img = self.image
        return pygame.Rect(int(self.x - img.get_width() * 0.24), int(self.y - img.get_height() * 0.72), max(12, int(img.get_width() * 0.48)), int(img.get_height() * 0.72))
