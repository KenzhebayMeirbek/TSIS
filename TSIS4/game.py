# game.py — Основная логика игры (змейка, еда, бонусы, препятствия)

import pygame
import random
from config import *


# ─────────────────────────────────────────────────────────────────────────────
# Вспомогательная функция
# ─────────────────────────────────────────────────────────────────────────────

def rand_cell(exclude: set) -> tuple:
    """Возвращает случайную клетку, которой нет в *exclude*."""
    while True:
        c = (random.randint(0, GRID_COLS - 1), random.randint(0, GRID_ROWS - 1))
        if c not in exclude:
            return c


# ─────────────────────────────────────────────────────────────────────────────
# Еда
# ─────────────────────────────────────────────────────────────────────────────

class Food:
    """
    тип: 'normal' | 'bonus' | 'poison'
    """
    POINTS   = {"normal": 10, "bonus": 30, "poison": 0}
    COLORS   = {
        "normal": FOOD_NORMAL_COLOR,
        "bonus":  FOOD_BONUS_COLOR,
        "poison": FOOD_POISON_COLOR,
    }
    TIMEOUTS = {
        "normal": None,
        "bonus":  BONUS_FOOD_TIMEOUT,
        "poison": POISON_FOOD_TIMEOUT,
    }

    def __init__(self, ftype: str, pos: tuple):
        self.type    = ftype
        self.pos     = pos
        self.spawned = pygame.time.get_ticks()
        self.timeout = self.TIMEOUTS[ftype]

    @property
    def color(self):
        return self.COLORS[self.type]

    @property
    def points(self):
        return self.POINTS[self.type]

    def is_expired(self) -> bool:
        if self.timeout is None:
            return False
        return pygame.time.get_ticks() - self.spawned > self.timeout

    def draw(self, surface: pygame.Surface):
        x = self.pos[0] * CELL_SIZE
        y = self.pos[1] * CELL_SIZE
        rect = pygame.Rect(x + 2, y + 2, CELL_SIZE - 4, CELL_SIZE - 4)
        pygame.draw.rect(surface, self.color, rect, border_radius=4)
        # Эффект мигания перед исчезновением
        if self.timeout and pygame.time.get_ticks() - self.spawned > self.timeout - 2000:
            if (pygame.time.get_ticks() // 200) % 2 == 0:
                pygame.draw.rect(surface, WHITE, rect, width=1, border_radius=4)


# ─────────────────────────────────────────────────────────────────────────────
# Бонус (Power-up)
# ─────────────────────────────────────────────────────────────────────────────

class PowerUp:
    COLORS = {
        "speed":  PU_SPEED_COLOR,
        "slow":   PU_SLOW_COLOR,
        "shield": PU_SHIELD_COLOR,
    }
    SYMBOLS = {"speed": "→→", "slow": "←←", "shield": "☆"}

    def __init__(self, putype: str, pos: tuple):
        self.type    = putype
        self.pos     = pos
        self.spawned = pygame.time.get_ticks()

    @property
    def color(self):
        return self.COLORS[self.type]

    def is_expired(self) -> bool:
        return pygame.time.get_ticks() - self.spawned > POWERUP_FIELD_TIMEOUT

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        x = self.pos[0] * CELL_SIZE
        y = self.pos[1] * CELL_SIZE
        rect = pygame.Rect(x + 1, y + 1, CELL_SIZE - 2, CELL_SIZE - 2)
        pygame.draw.rect(surface, self.color, rect, border_radius=5)
        pygame.draw.rect(surface, WHITE, rect, width=1, border_radius=5)


# ─────────────────────────────────────────────────────────────────────────────
# Состояние игры
# ─────────────────────────────────────────────────────────────────────────────

class GameState:
    """Инкапсулирует одну игровую сессию."""

    def __init__(self, settings: dict, personal_best: int):
        self.settings      = settings
        self.personal_best = personal_best

        # Змейка
        start = (GRID_COLS // 2, GRID_ROWS // 2)
        self.body = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
        self.direction  = (1, 0)
        self.next_dir   = (1, 0)
        self.grew       = False

        # Счет / уровень
        self.score        = 0
        self.level        = 1
        self.food_eaten   = 0
        self.speed        = BASE_SPEED   # скорость (клеток в секунду)

        # Препятствия (появляются с уровня 3)
        self.obstacles: set = set()
        
        # Бонус (максимум один на поле)
        self.powerup: PowerUp | None = None
        self.pu_next_spawn = pygame.time.get_ticks() + random.randint(8000, 15000)

        # Список еды (обычная всегда есть)
        self.foods: list[Food] = []
        self.spawn_food("normal")

        # Активный эффект
        self.active_effect: str | None = None
        self.effect_end: int = 0
        self.shield_active = False

        # Флаг окончания игры
        self.over    = False
        self.over_reason = ""

        # Шрифты
        pygame.font.init()
        self.font_sm = pygame.font.SysFont("consolas", 14)
        self.font_md = pygame.font.SysFont("consolas", 18, bold=True)

        # Таймеры появления еды
        self._poison_timer   = pygame.time.get_ticks() + random.randint(10000, 20000)
        self._bonus_timer    = pygame.time.get_ticks() + random.randint(5000, 12000)

    # ── Занятые клетки ─────────────────────────────────────────────────────

    def _occupied(self) -> set:
        occ = set(self.body)
        occ.update(self.obstacles)
        for f in self.foods:
            occ.add(f.pos)
        if self.powerup:
            occ.add(self.powerup.pos)
        return occ

    # ── Спавн еды ──────────────────────────────────────────────────────────

    def spawn_food(self, ftype: str):
        pos = rand_cell(self._occupied())
        self.foods.append(Food(ftype, pos))

    # ── Спавн бонусов и яда ────────────────────────────────────────────────

    def _maybe_spawn_extras(self):
        now = pygame.time.get_ticks()
        # Бонусная еда
        bonus_exists = any(f.type == "bonus" for f in self.foods)
        if not bonus_exists and now >= self._bonus_timer:
            self.spawn_food("bonus")
            self._bonus_timer = now + random.randint(8000, 18000)

        # Ядовитая еда
        poison_exists = any(f.type == "poison" for f in self.foods)
        if not poison_exists and now >= self._poison_timer:
            self.spawn_food("poison")
            self._poison_timer = now + random.randint(12000, 22000)

    # ── Спавн бонусов (power-up) ───────────────────────────────────────────

    def _maybe_spawn_powerup(self):
        now = pygame.time.get_ticks()
        if self.powerup is None and now >= self.pu_next_spawn:
            putype = random.choice(["speed", "slow", "shield"])
            pos    = rand_cell(self._occupied())
            self.powerup = PowerUp(putype, pos)
            self.pu_next_spawn = now + random.randint(12000, 20000)

    # ── Размещение препятствий ─────────────────────────────────────────────

    def place_obstacles(self):
        """Добавляет препятствия при повышении уровня."""
        if self.level < 3:
            return
        count = OBSTACLE_BLOCKS_PER_LEVEL
        head  = self.body[0]
        safe_radius = 4   # безопасная зона вокруг головы

        for _ in range(count):
            attempts = 0
            while attempts < 200:
                pos = rand_cell(self._occupied())
                dx  = abs(pos[0] - head[0])
                dy  = abs(pos[1] - head[1])
                if dx > safe_radius or dy > safe_radius:
                    self.obstacles.add(pos)
                    break
                attempts += 1

    # ── Управление ─────────────────────────────────────────────────────────

    def handle_key(self, key):
        opposites = {(1,0):(-1,0), (-1,0):(1,0), (0,1):(0,-1), (0,-1):(0,1)}
        dirs = {
            pygame.K_UP:    (0, -1),
            pygame.K_DOWN:  (0,  1),
            pygame.K_LEFT:  (-1, 0),
            pygame.K_RIGHT: (1,  0),
            pygame.K_w:     (0, -1),
            pygame.K_s:     (0,  1),
            pygame.K_a:     (-1, 0),
            pygame.K_d:     (1,  0),
        }
        nd = dirs.get(key)
        if nd and nd != opposites.get(self.direction):
            self.next_dir = nd


# ── Обновление игры (каждый кадр) ──────────────────────────────────────

    def update(self):
        if self.over:
            return

        now = pygame.time.get_ticks()

        # Завершение действия эффекта
        if self.active_effect and now >= self.effect_end:
            self.active_effect = None
            self.speed = BASE_SPEED + (self.level - 1) * SPEED_INCREMENT

        self.direction = self.next_dir

        # Движение змейки
        head = (self.body[0][0] + self.direction[0],
                self.body[0][1] + self.direction[1])

        # Столкновение со стеной
        if not (0 <= head[0] < GRID_COLS and 0 <= head[1] < GRID_ROWS):
            if self.shield_active:
                self.shield_active = False
                self.active_effect = None
                return
            self.over = True
            self.over_reason = "Удар о стену!"
            return

        # Столкновение с собой
        if head in self.body[:-1]:
            if self.shield_active:
                self.shield_active = False
                self.active_effect = None
                return
            self.over = True
            self.over_reason = "Укус самой себя!"
            return

        # Столкновение с препятствием
        if head in self.obstacles:
            if self.shield_active:
                self.shield_active = False
                self.active_effect = None
                return
            self.over = True
            self.over_reason = "Удар о препятствие!"
            return

        self.body.insert(0, head)

        # Проверка еды
        ate_food = False
        for f in list(self.foods):
            if head == f.pos:
                if f.type == "poison":
                    # Уменьшение длины змейки
                    self.body = self.body[:max(1, len(self.body) - 2)]
                    if len(self.body) <= 1:
                        self.over = True
                        self.over_reason = "Отравление!"
                        return
                else:
                    self.score += f.points
                    self.food_eaten += 1
                self.foods.remove(f)
                ate_food = True

                # Гарантия наличия обычной еды
                has_normal = any(ff.type == "normal" for ff in self.foods)
                if not has_normal:
                    self.spawn_food("normal")
                break

        if not ate_food:
            self.body.pop()   # без еды — без роста

        # Проверка бонуса
        if self.powerup and head == self.powerup.pos:
            self._apply_powerup(self.powerup.type)
            self.powerup = None
            self.pu_next_spawn = now + random.randint(10000, 18000)

        # Повышение уровня
        if self.food_eaten >= self.level * FOOD_PER_LEVEL:
            self.level += 1
            if not (self.active_effect in ("speed", "slow")):
                self.speed = BASE_SPEED + (self.level - 1) * SPEED_INCREMENT
            self.place_obstacles()

        # Удаление просроченной еды
        self.foods = [f for f in self.foods if not f.is_expired()]
        has_normal = any(f.type == "normal" for f in self.foods)
        if not has_normal:
            self.spawn_food("normal")

        # Удаление бонуса с поля
        if self.powerup and self.powerup.is_expired():
            self.powerup = None
            self.pu_next_spawn = now + random.randint(8000, 15000)

        # Попытка спавна дополнительной еды/бонусов
        self._maybe_spawn_extras()
        self._maybe_spawn_powerup()

    def _apply_powerup(self, putype: str):
        now = pygame.time.get_ticks()
        base_speed = BASE_SPEED + (self.level - 1) * SPEED_INCREMENT

        if putype == "speed":
            self.speed = base_speed + 4
            self.active_effect = "speed"
            self.effect_end    = now + POWERUP_EFFECT_DURATION
            self.shield_active = False

        elif putype == "slow":
            self.speed = max(2, base_speed - 3)
            self.active_effect = "slow"
            self.effect_end    = now + POWERUP_EFFECT_DURATION
            self.shield_active = False

        elif putype == "shield":
            self.shield_active = True
            self.active_effect = "shield"
            self.effect_end    = now + 30000  # щит действует до использования

    # ── Отрисовка ──────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface):
        snake_color = tuple(self.settings.get("snake_color", [0, 200, 0]))
        game_rect   = pygame.Rect(0, 0, GRID_COLS * CELL_SIZE, GRID_ROWS * CELL_SIZE)

        # Фон игрового поля
        pygame.draw.rect(surface, DARK_GRAY, game_rect)

        # Сетка (если включена)
        if self.settings.get("grid_overlay", True):
            for col in range(GRID_COLS):
                pygame.draw.line(surface, GRAY,
                                 (col * CELL_SIZE, 0),
                                 (col * CELL_SIZE, GRID_ROWS * CELL_SIZE))
            for row in range(GRID_ROWS):
                pygame.draw.line(surface, GRAY,
                                 (0, row * CELL_SIZE),
                                 (GRID_COLS * CELL_SIZE, row * CELL_SIZE))

        # Препятствия
        for obs in self.obstacles:
            r = pygame.Rect(obs[0]*CELL_SIZE+1, obs[1]*CELL_SIZE+1,
                            CELL_SIZE-2, CELL_SIZE-2)
            pygame.draw.rect(surface, OBSTACLE_COLOR, r)
            pygame.draw.rect(surface, (80, 60, 40), r, 1)

        # Еда
        for f in self.foods:
            f.draw(surface)

        # Бонус
        if self.powerup:
            self.powerup.draw(surface, self.font_sm)

        # Змейка
        for i, seg in enumerate(self.body):
            r = pygame.Rect(seg[0]*CELL_SIZE+1, seg[1]*CELL_SIZE+1,
                            CELL_SIZE-2, CELL_SIZE-2)
            col = snake_color if i > 0 else WHITE
            pygame.draw.rect(surface, col, r, border_radius=3)

        # Боковая панель
        self._draw_sidebar(surface)

    def _draw_sidebar(self, surface: pygame.Surface):
        sx = SIDEBAR_X

        # Фон панели
        pygame.draw.rect(surface, BLACK,
                         pygame.Rect(sx, 0, WINDOW_WIDTH - sx, WINDOW_HEIGHT))
        pygame.draw.line(surface, GRAY, (sx, 0), (sx, WINDOW_HEIGHT), 2)

        y = 20

        def label(text, color=WHITE, font=None):
            nonlocal y
            f = font or self.font_md
            surf = f.render(text, True, color)
            surface.blit(surf, (sx + 10, y))
            y += surf.get_height() + 6

        label("SNAKE", GOLD)
        y += 4
        label(f"Score:  {self.score}")
        label(f"Level:  {self.level}")
        label(f"Record:   {self.personal_best}")
        label(f"Lenght: {len(self.body)}")
        y += 10
        label(f"Speed:  {self.speed}", LIGHT_GRAY, self.font_sm)

        # Активный эффект
        if self.active_effect:
            now = pygame.time.get_ticks()
            if self.active_effect == "shield":
                label("The shield is activated", PU_SHIELD_COLOR)
            else:
                rem = max(0, self.effect_end - now) // 1000
                colors = {"speed": PU_SPEED_COLOR, "slow": PU_SLOW_COLOR}
                label(f"{self.active_effect.upper()} ({rem}s)",
                      colors.get(self.active_effect, WHITE))

        y += 10
        label("Control:", LIGHT_GRAY, self.font_sm)
        label("WASD / Arrows", LIGHT_GRAY, self.font_sm)
        label("ESC: menu", LIGHT_GRAY, self.font_sm)

        # Легенда
        y = WINDOW_HEIGHT - 160
        label("── Food ──", LIGHT_GRAY, self.font_sm)
        items = [
            (" Regular food  +10", FOOD_NORMAL_COLOR),
            (" Bonus   +30", FOOD_BONUS_COLOR),
            (" Venom      -2 сегм.", FOOD_POISON_COLOR),
        ]
        for txt, col in items:
            surf = self.font_sm.render(txt, True, col)
            surface.blit(surf, (sx + 10, y))
            y += surf.get_height() + 4

        y += 4
        label("── Bonuses ──", LIGHT_GRAY, self.font_sm)
        pus = [
            (" Acceleration", PU_SPEED_COLOR),
            (" Slowing down", PU_SLOW_COLOR),
            (" Shield",      PU_SHIELD_COLOR),
        ]
        for txt, col in pus:
            surf = self.font_sm.render(txt, True, col)
            surface.blit(surf, (sx + 10, y))
            y += surf.get_height() + 4