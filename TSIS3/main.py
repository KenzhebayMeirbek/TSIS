"""
main.py — Racer TSIS 3
Run: python main.py
Controls: Arrow keys / WASD to move
"""

import pygame
import sys
import random

from racer import (
    Player, TrafficCar, Obstacle, Coin, PowerUp,
    SCREEN_W, SCREEN_H, ROAD_X, ROAD_W, ROAD_COLOR, LANE_COLOR,
    GRASS_COLOR, LANE_COUNT, LANE_W, TRAFFIC_H, DIFFICULTY_PARAMS,
    POWERUP_COLORS, NITRO_DURATION,
)
from ui import main_menu, settings_screen, leaderboard_screen, game_over_screen
from persistence import load_settings, save_score

FPS = 60


# ── Движение дороги (фон, анимация трассы) ──────────────────────────────────
class RoadScroller:
    STRIPE_H   = 40
    STRIPE_GAP = 40

    def __init__(self):
        self.offset = 0.0

    def update(self, speed):
        # Сдвиг полос дороги
        self.offset = (self.offset + speed) % (self.STRIPE_H + self.STRIPE_GAP)

    def draw(self, surface):
        surface.fill(GRASS_COLOR)

        # Дорога
        pygame.draw.rect(surface, ROAD_COLOR, (ROAD_X, 0, ROAD_W, SCREEN_H))

        # Разметка полос
        for lane in range(1, LANE_COUNT):
            lx = ROAD_X + lane * LANE_W
            y  = -self.STRIPE_H + self.offset
            while y < SCREEN_H:
                pygame.draw.rect(surface, LANE_COLOR, (lx - 2, int(y), 4, self.STRIPE_H))
                y += self.STRIPE_H + self.STRIPE_GAP

        # Границы дороги
        pygame.draw.rect(surface, (200, 200, 200), (ROAD_X - 4, 0, 4, SCREEN_H))
        pygame.draw.rect(surface, (200, 200, 200), (ROAD_X + ROAD_W, 0, 4, SCREEN_H))


# ── HUD (интерфейс игрока) ───────────────────────────────────────────────────
def draw_hud(surface, score, coins, distance, level, active_pu, pu_remaining_ms, player):
    font_sm = pygame.font.SysFont("monospace", 14)
    font_md = pygame.font.SysFont("monospace", 16, bold=True)

    # Левая панель статистики
    lines = [
        f"Score   {score}",
        f"Coins   {coins}",
        f"Dist    {distance}m",
        f"Level   {level}",
    ]
    for i, line in enumerate(lines):
        img = font_sm.render(line, True, (220, 220, 220))
        surface.blit(img, (8, 8 + i * 22))

    # Активный бонус
    if active_pu:
        secs = max(0, pu_remaining_ms // 1000)
        col  = POWERUP_COLORS.get(active_pu, (255, 255, 255))
        box  = pygame.Rect(SCREEN_W - 160, 8, 152, 40)
        pygame.draw.rect(surface, (20, 20, 35), box, border_radius=6)
        pygame.draw.rect(surface, col, box, 2, border_radius=6)
        img = font_md.render(f"{active_pu.upper()} {secs}s", True, col)
        surface.blit(img, (box.x + 6, box.y + 10))

    # Щит игрока
    if player.shield:
        img = font_sm.render("SHIELD ACTIVE", True, (80, 180, 255))
        surface.blit(img, (SCREEN_W - 160, 56))


# ── Основной игровой цикл ────────────────────────────────────────────────────
def run_game(screen, clock, username, settings):
    diff_key = settings.get("difficulty", "normal")
    params   = DIFFICULTY_PARAMS[diff_key]

    road       = RoadScroller()
    player     = Player(settings.get("car_color", [50, 180, 255]))
    road_speed = float(params["base_speed"])

    # Списки игровых объектов
    traffic_list  = []
    obstacle_list = []
    coin_list     = []
    powerup_list  = []

    score = 0
    coins_count = 0
    distance = 0
    level = 1
    frame_count = 0

    active_powerup    = None
    powerup_end_ticks = 0

    running = True
    while running:
        now = pygame.time.get_ticks()

        # ── Обработка событий (выход, ESC) ───────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        player.move(keys)
        player.update_powerup(now)

        # ── Сложность увеличивается со временем ──────────────────────────
        level = 1 + frame_count // (FPS * 20)
        road_speed = params["base_speed"] + (level - 1) * 0.5
        if player.nitro:
            road_speed += 4

        # Интервалы спавна объектов уменьшаются
        traffic_interval  = max(20, params["traffic_interval"] - level * 5)
        obstacle_interval = max(40, params["obstacle_interval"] - level * 8)

        # ── Спавн машин ──────────────────────────────────────────────────
        if frame_count % traffic_interval == 0:
            traffic_list.append(TrafficCar(speed=random.uniform(0, 2)))

        # ── Спавн препятствий ────────────────────────────────────────────
        if frame_count % obstacle_interval == 0:
            obstacle_list.append(
                Obstacle(player_lane=int((player.x - ROAD_X) // LANE_W))
            )

        # ── Монеты ───────────────────────────────────────────────────────
        if frame_count % 40 == 0:
            coin_list.append(Coin())

        # ── Пауэр-апы ────────────────────────────────────────────────────
        if frame_count % 300 == 0 and not any(p.active for p in powerup_list):
            powerup_list.append(PowerUp())

        # ── Обновление объектов ──────────────────────────────────────────
        road.update(road_speed)
        distance = frame_count * int(road_speed) // FPS

        for obj in traffic_list + obstacle_list + coin_list + powerup_list:
            obj.update(road_speed)

        # Очистка неактивных объектов
        traffic_list  = [t for t in traffic_list if t.active]
        obstacle_list = [o for o in obstacle_list if o.active]
        coin_list     = [c for c in coin_list if c.active]
        powerup_list  = [p for p in powerup_list if p.active]

        pr = player.rect  # хитбокс игрока

        # ── Столкновения ────────────────────────────────────────────────
        for t in traffic_list:
            if pr.colliderect(t.rect):
                if player.shield:
                    player.shield = False
                    t.active = False
                else:
                    save_score(username, score, distance)
                    return game_over_screen(screen, clock, username, score, distance, coins_count)

        for o in obstacle_list:
            if pr.colliderect(o.rect):
                if player.shield:
                    player.shield = False
                    o.active = False
                else:
                    save_score(username, score, distance)
                    return game_over_screen(screen, clock, username, score, distance, coins_count)

        # ── Сбор монет ──────────────────────────────────────────────────
        for c in coin_list:
            if pr.colliderect(c.rect):
                coins_count += c.value
                score += c.value * 10
                c.active = False

        # ── Сбор пауэр-апов ─────────────────────────────────────────────
        for p in powerup_list:
            if pr.colliderect(p.rect) and p.active:
                p.active = False
                active_powerup = p.kind

                if p.kind == "nitro":
                    player.nitro = True
                    player.nitro_end = now + NITRO_DURATION
                    powerup_end_ticks = now + NITRO_DURATION

                elif p.kind == "shield":
                    player.shield = True
                    powerup_end_ticks = now + 30000

                elif p.kind == "repair":
                    # Удаление ближайших препятствий
                    obstacle_list = [o for o in obstacle_list if abs(o.y - player.y) > 150]

        # ── Отрисовка ───────────────────────────────────────────────────
        road.draw(screen)

        for obj in traffic_list + obstacle_list + coin_list + powerup_list:
            obj.draw(screen)

        player.draw(screen)

        draw_hud(screen, score, coins_count, distance, level,
                 active_powerup, max(0, powerup_end_ticks - now), player)

        pygame.display.flip()
        clock.tick(FPS)
        frame_count += 1

    save_score(username, score, distance)
    return "menu"


# ── Управление состояниями игры ─────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Racer — TSIS 3")
    clock = pygame.time.Clock()

    state = "menu"
    username = "Player"

    while True:
        settings = load_settings()

        if state == "menu":
            result = main_menu(screen, clock)
            if result[0] == "play":
                username = result[1]
                state = "game"
            elif result[0] == "leaderboard":
                state = "leaderboard"
            elif result[0] == "settings":
                state = "settings"
            else:
                pygame.quit(); sys.exit()

        elif state == "game":
            state = run_game(screen, clock, username, settings)

        elif state == "settings":
            settings_screen(screen, clock)
            state = "menu"

        elif state == "leaderboard":
            leaderboard_screen(screen, clock)
            state = "menu"

        else:
            state = "menu"


if __name__ == "__main__":
    main()