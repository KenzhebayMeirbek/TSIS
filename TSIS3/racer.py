"""
racer.py — Игровые объекты Racer (TSIS 3)
Машина игрока, трафик, препятствия, монеты, бонусы.
"""

import pygame
import random

# ── Константы уровня и дороги ───────────────────────────────────────────────
SCREEN_W  = 800
SCREEN_H  = 600
ROAD_X    = 150
ROAD_W    = 500
LANE_COUNT = 4
LANE_W    = ROAD_W // LANE_COUNT

ROAD_COLOR  = (60,  60,  60)
LANE_COLOR  = (200, 200,  80)
GRASS_COLOR = (40, 120,  40)

CAR_W, CAR_H = 40, 70
TRAFFIC_W, TRAFFIC_H = 40, 70

# Настройки сложности (влияние на спавн и скорость)
DIFFICULTY_PARAMS = {
    "easy":   {"traffic_interval": 120, "obstacle_interval": 200, "base_speed": 4},
    "normal": {"traffic_interval":  80, "obstacle_interval": 140, "base_speed": 6},
    "hard":   {"traffic_interval":  50, "obstacle_interval":  90, "base_speed": 9},
}

# Время жизни бонусов
POWERUP_TIMEOUT = 8000
NITRO_DURATION  = 4000

# Цвета бонусов
POWERUP_COLORS = {
    "nitro":  (255, 220,  50),
    "shield": ( 80, 180, 255),
    "repair": ( 80, 220, 100),
}


# ── Работа с полосами дороги ────────────────────────────────────────────────

def lane_center_x(lane: int) -> int:
    """Центр полосы по индексу"""
    return ROAD_X + lane * LANE_W + LANE_W // 2


def random_lane_x(exclude_lane=None) -> tuple:
    """Случайная полоса (можно исключить одну, например игрока)"""
    lanes = list(range(LANE_COUNT))
    if exclude_lane is not None and len(lanes) > 1:
        lanes = [l for l in lanes if l != exclude_lane]
    lane = random.choice(lanes)
    return lane, lane_center_x(lane)


# ── Игрок ────────────────────────────────────────────────────────────────────

class Player:
    """Машина игрока"""

    SPEED_X = 5

    def __init__(self, color):
        self.color = tuple(color)
        self.x = float(lane_center_x(LANE_COUNT // 2))
        self.y = float(SCREEN_H - CAR_H - 20)

        self.shield = False   # защита от столкновений
        self.nitro = False    # ускорение
        self.nitro_end = 0

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - CAR_W // 2,
                           int(self.y) - CAR_H // 2,
                           CAR_W, CAR_H)

    def move(self, keys):
        # Управление влево/вправо
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.SPEED_X
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.SPEED_X

        # Ограничение по дороге
        self.x = max(ROAD_X + CAR_W // 2,
                     min(ROAD_X + ROAD_W - CAR_W // 2, self.x))

    def update_powerup(self, now):
        # Отключение нитро по времени
        if self.nitro and now > self.nitro_end:
            self.nitro = False

    def draw(self, surface):
        r = self.rect

        # Машина
        pygame.draw.rect(surface, self.color, r, border_radius=6)

        # Лобовое стекло
        ws = pygame.Rect(r.x + 5, r.y + 8, r.w - 10, 16)
        pygame.draw.rect(surface, (160, 220, 255), ws, border_radius=3)

        # Колёса
        for wx, wy in [
            (r.x - 4, r.y + 6), (r.x + r.w - 8, r.y + 6),
            (r.x - 4, r.y + r.h - 18), (r.x + r.w - 8, r.y + r.h - 18)
        ]:
            pygame.draw.rect(surface, (20, 20, 20),
                             pygame.Rect(wx, wy, 12, 16), border_radius=3)

        # Щит (визуальный эффект)
        if self.shield:
            pygame.draw.rect(surface, (80, 180, 255),
                             r.inflate(8, 8), 3, border_radius=8)


# ── Машины трафика ───────────────────────────────────────────────────────────

class TrafficCar:
    """Вражеские машины"""

    def __init__(self, speed):
        self.lane = random.randint(0, LANE_COUNT - 1)
        self.x = float(lane_center_x(self.lane))
        self.y = float(-TRAFFIC_H)
        self.speed = speed
        self.color = random.choice([
            (220,  60,  60), (220, 140,  40),
            (180,  60, 180), (200, 200,  60),
        ])
        self.active = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - TRAFFIC_W // 2,
                           int(self.y) - TRAFFIC_H // 2,
                           TRAFFIC_W, TRAFFIC_H)

    def update(self, road_speed):
        # Движение вниз
        self.y += road_speed + self.speed

        # Удаление за экраном
        if self.y > SCREEN_H + TRAFFIC_H:
            self.active = False

    def draw(self, surface):
        r = self.rect
        pygame.draw.rect(surface, self.color, r, border_radius=5)


# ── Препятствия ──────────────────────────────────────────────────────────────

class Obstacle:
    """Препятствия на дороге"""

    SIZE = (50, 30)

    def __init__(self, player_lane):
        self.x = float(random_lane_x(exclude_lane=player_lane)[1])
        self.y = float(-40)
        self.active = True

    @property
    def rect(self):
        w, h = self.SIZE
        return pygame.Rect(int(self.x) - w // 2,
                           int(self.y) - h // 2,
                           w, h)

    def update(self, road_speed):
        self.y += road_speed
        if self.y > SCREEN_H + 60:
            self.active = False

    def draw(self, surface):
        pygame.draw.rect(surface, (255, 80, 80), self.rect, border_radius=4)


# ── Монеты ───────────────────────────────────────────────────────────────────

class Coin:
    """Сборные монеты"""

    RADIUS = 12

    def __init__(self):
        self.x = float(random_lane_x()[1])
        self.y = float(-20)

        # Редкость и ценность
        self.value = random.choice([1, 3, 5])
        self.active = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - self.RADIUS,
                           int(self.y) - self.RADIUS,
                           self.RADIUS * 2,
                           self.RADIUS * 2)

    def update(self, road_speed):
        self.y += road_speed
        if self.y > SCREEN_H + 30:
            self.active = False

    def draw(self, surface):
        pygame.draw.circle(surface, (255, 215, 0),
                           (int(self.x), int(self.y)), self.RADIUS)


# ── Бонусы ───────────────────────────────────────────────────────────────────

class PowerUp:
    """Бонусы (нитро / щит / ремонт)"""

    SIZE = 30

    def __init__(self):
        self.kind = random.choice(["nitro", "shield", "repair"])
        self.x = float(random_lane_x()[1])
        self.y = float(-20)
        self.active = True
        self.spawned_at = pygame.time.get_ticks()

    @property
    def rect(self):
        s = self.SIZE
        return pygame.Rect(int(self.x) - s // 2,
                           int(self.y) - s // 2,
                           s, s)

    def update(self, road_speed):
        # Движение вниз
        self.y += road_speed

        # Удаление за экраном или по таймеру
        if (self.y > SCREEN_H + 40 or
                pygame.time.get_ticks() - self.spawned_at > POWERUP_TIMEOUT):
            self.active = False

    def draw(self, surface):
        color = POWERUP_COLORS[self.kind]
        pygame.draw.rect(surface, color, self.rect, border_radius=6)