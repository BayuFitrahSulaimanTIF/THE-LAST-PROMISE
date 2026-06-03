import pygame

from src.config import ASSETS

class AssetLoader:
    def __init__(self):
        self.cache = {}
        self.missing = pygame.Surface((64, 64), pygame.SRCALPHA)
        self.missing.fill((255, 0, 255, 180))
        pygame.draw.line(self.missing, (0, 0, 0), (0, 0), (63, 63), 4)
        pygame.draw.line(self.missing, (0, 0, 0), (63, 0), (0, 63), 4)

    def image(self, rel, alpha=True):
        key = (rel, alpha)
        if key in self.cache:
            return self.cache[key]
        path = ASSETS / rel
        try:
            img = pygame.image.load(str(path))
            img = img.convert_alpha() if alpha else img.convert()
        except Exception:
            img = self.missing.copy()
        self.cache[key] = img
        return img

    def sequence(self, folder, prefix, count):
        return [self.image(f"{folder}/{prefix}_{i}.png") for i in range(count)]

    def sequence_auto(self, folder, prefix):
        path = ASSETS / folder
        frames = []
        if path.exists():
            files = sorted(path.glob(f"{prefix}_*.png"), key=lambda p: int(p.stem.split("_")[-1]) if p.stem.split("_")[-1].isdigit() else 0)
            for file in files:
                frames.append(self.image(str(file.relative_to(ASSETS)).replace("\\", "/")))
        return frames or [self.missing.copy()]
