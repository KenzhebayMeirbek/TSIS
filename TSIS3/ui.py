"""
ui.py — Screen rendering for Racer (TSIS 3).
All screens: Main Menu, Settings, Leaderboard, Game Over.
Each screen returns the next state string.
"""

import pygame
from persistence import load_leaderboard, load_settings, save_settings

# ── Colors (UI theme) ─────────────────────────────────────────────────────────
BG        = (15,  15,  25)
PANEL     = (30,  30,  50)
ACCENT    = (50, 180, 255)
WHITE     = (240, 240, 240)
GRAY      = (130, 130, 150)
RED       = (230,  70,  70)
GREEN     = ( 70, 210, 100)
YELLOW    = (255, 210,  50)
DARK_GRAY = ( 50,  50,  70)

SCREEN_W  = 800
SCREEN_H  = 600


# ── Shared UI helpers ─────────────────────────────────────────────────────────

def _font(size, bold=False):
    return pygame.font.SysFont("monospace", size, bold=bold)


def _text(surface, msg, size, color, cx, y, bold=False):
    # Центрированный текст (используется почти везде)
    f   = _font(size, bold)
    img = f.render(msg, True, color)
    surface.blit(img, (cx - img.get_width() // 2, y))
    return img.get_height()


def _button(surface, label, rect, hover, selected=False):
    # Кнопка с hover + selected состоянием (UI логика)
    col = ACCENT if selected else (DARK_GRAY if not hover else (70, 70, 100))
    pygame.draw.rect(surface, col, rect, border_radius=8)
    pygame.draw.rect(surface, ACCENT if hover or selected else GRAY, rect, 2, border_radius=8)

    f   = _font(16, bold=selected)
    img = f.render(label, True, WHITE)
    surface.blit(img, (rect.centerx - img.get_width() // 2,
                       rect.centery - img.get_height() // 2))


def _input_box(surface, label, value, rect, active):
    # Поле ввода username (мигающий курсор через "|")
    border = ACCENT if active else GRAY
    pygame.draw.rect(surface, (20, 20, 35), rect, border_radius=6)
    pygame.draw.rect(surface, border, rect, 2, border_radius=6)

    f   = _font(16)
    lbl = f.render(label, True, GRAY)
    surface.blit(lbl, (rect.x, rect.y - 22))

    display = value + ("|" if active else "")
    val = f.render(display, True, WHITE)
    surface.blit(val, (rect.x + 8, rect.centery - val.get_height() // 2))


# ── Main Menu ─────────────────────────────────────────────────────────────────

def main_menu(screen, clock):
    """
    Главный экран:
    возвращает: 'play' | 'leaderboard' | 'settings' | 'quit'
    """
    username = ""
    username_active = True

    # кнопки меню (состояния игры)
    btn_labels = ["Play", "Leaderboard", "Settings", "Quit"]
    btn_actions = ["play", "leaderboard", "settings", "quit"]

    btn_w, btn_h = 220, 46
    btn_x = SCREEN_W // 2 - btn_w // 2
    btn_start_y = 300

    while True:
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():

            # закрытие окна
            if event.type == pygame.QUIT:
                return "quit"

            # ввод имени игрока
            if event.type == pygame.KEYDOWN:
                if username_active:
                    if event.key == pygame.K_BACKSPACE:
                        username = username[:-1]
                    elif event.key == pygame.K_RETURN:
                        username_active = False
                    elif event.unicode.isprintable() and len(username) < 16:
                        username += event.unicode

            # клик мышью по UI
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                username_active = False

                # проверка поля имени
                ubox = pygame.Rect(SCREEN_W // 2 - 140, 230, 280, 40)
                if ubox.collidepoint(mouse):
                    username_active = True

                # обработка кнопок меню
                for i, action in enumerate(btn_actions):
                    r = pygame.Rect(btn_x, btn_start_y + i * 58, btn_w, btn_h)
                    if r.collidepoint(mouse):
                        if action == "play":
                            if not username.strip():
                                username_active = True
                                continue
                            return "play", username.strip()
                        return action, ""

        # ── DRAW ───────────────────────────────────────────────────────────
        screen.fill(BG)

        _text(screen, "RACER", 56, ACCENT, SCREEN_W // 2, 60, bold=True)
        _text(screen, "TSIS 3", 18, GRAY, SCREEN_W // 2, 125)

        # декоративные линии дороги
        for lx in range(150, 650, 120):
            pygame.draw.line(screen, (40, 40, 60), (lx, 0), (lx, SCREEN_H), 2)

        # username input
        ubox = pygame.Rect(SCREEN_W // 2 - 140, 230, 280, 40)
        _input_box(screen, "Your Name:", username, ubox, username_active)

        # кнопки меню
        for i, label in enumerate(btn_labels):
            r = pygame.Rect(btn_x, btn_start_y + i * 58, btn_w, btn_h)
            _button(screen, label, r, r.collidepoint(mouse))

        pygame.display.flip()
        clock.tick(60)


# ── Settings Screen ───────────────────────────────────────────────────────────

def settings_screen(screen, clock):
    """
    Настройки игры (difficulty, sound, car color)
    возвращает: 'menu'
    """
    settings = load_settings()
    difficulties = ["easy", "normal", "hard"]

    CAR_PRESETS = [
        (50,  180, 255),
        (255,  80,  80),
        (80,  220, 100),
        (255, 180,  40),
        (200,  80, 200),
        (255, 255, 255),
    ]

    back_rect = pygame.Rect(SCREEN_W // 2 - 100, SCREEN_H - 80, 200, 44)

    while True:
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                save_settings(settings)  # сохраняем перед выходом
                return "menu"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

                # toggle sound
                st_rect = pygame.Rect(SCREEN_W // 2 - 100, 160, 200, 40)
                if st_rect.collidepoint(mouse):
                    settings["sound"] = not settings["sound"]

                # difficulty change
                for di, diff in enumerate(difficulties):
                    dr = pygame.Rect(160 + di * 160, 260, 140, 40)
                    if dr.collidepoint(mouse):
                        settings["difficulty"] = diff

                # car color select
                for ci, col in enumerate(CAR_PRESETS):
                    cr = pygame.Rect(160 + ci * 74, 360, 56, 56)
                    if cr.collidepoint(mouse):
                        settings["car_color"] = list(col)

                # back button (save + exit)
                if back_rect.collidepoint(mouse):
                    save_settings(settings)
                    return "menu"

        # ── DRAW ───────────────────────────────────────────────────────────
        screen.fill(BG)

        _text(screen, "SETTINGS", 36, ACCENT, SCREEN_W // 2, 50, bold=True)

        # sound toggle UI
        _text(screen, "Sound", 18, GRAY, SCREEN_W // 2, 130)

        st_rect = pygame.Rect(SCREEN_W // 2 - 100, 160, 200, 40)
        lbl = "ON  ✓" if settings["sound"] else "OFF ✗"
        col = GREEN if settings["sound"] else RED
        pygame.draw.rect(screen, DARK_GRAY, st_rect, border_radius=8)
        pygame.draw.rect(screen, col, st_rect, 2, border_radius=8)
        _text(screen, lbl, 16, col, SCREEN_W // 2, 172)

        # difficulty buttons
        _text(screen, "Difficulty", 18, GRAY, SCREEN_W // 2, 225)
        for di, diff in enumerate(difficulties):
            dr = pygame.Rect(160 + di * 160, 260, 140, 40)
            sel = settings["difficulty"] == diff
            _button(screen, diff.capitalize(), dr, dr.collidepoint(mouse), selected=sel)

        # car color selection
        _text(screen, "Car Color", 18, GRAY, SCREEN_W // 2, 320)
        active_col = tuple(settings["car_color"])
        for ci, col in enumerate(CAR_PRESETS):
            cr = pygame.Rect(160 + ci * 74, 360, 56, 56)
            pygame.draw.rect(screen, col, cr, border_radius=8)
            pygame.draw.rect(screen, WHITE if tuple(col) == active_col else GRAY,
                             cr, 3 if tuple(col) == active_col else 1, border_radius=8)

        _button(screen, "Save & Back", back_rect, back_rect.collidepoint(mouse))

        pygame.display.flip()
        clock.tick(60)


# ── Leaderboard Screen ────────────────────────────────────────────────────────

def leaderboard_screen(screen, clock):
    """Показывает leaderboard (JSON файл)"""
    board = load_leaderboard()
    back_rect = pygame.Rect(SCREEN_W // 2 - 100, SCREEN_H - 70, 200, 44)

    while True:
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "menu"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if back_rect.collidepoint(mouse):
                    return "menu"
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return "menu"

        screen.fill(BG)

        _text(screen, "LEADERBOARD", 36, ACCENT, SCREEN_W // 2, 30, bold=True)

        # header row
        hx = [80, 200, 420, 590]
        headers = ["#", "Name", "Score", "Distance"]
        for hxi, h in zip(hx, headers):
            img = _font(14, bold=True).render(h, True, GRAY)
            screen.blit(img, (hxi, 100))

        pygame.draw.line(screen, GRAY, (60, 122), (SCREEN_W - 60, 122), 1)

        # empty state
        if not board:
            _text(screen, "No scores yet!", 18, GRAY, SCREEN_W // 2, 200)
        else:
            for i, entry in enumerate(board):
                y = 132 + i * 38
                row_col = YELLOW if i == 0 else WHITE

                # alternating background
                if i % 2 == 0:
                    pygame.draw.rect(screen, (25, 25, 40),
                                     pygame.Rect(60, y - 4, SCREEN_W - 120, 32),
                                     border_radius=4)

                vals = [
                    str(i + 1),
                    entry.get("name", "?"),
                    str(entry.get("score", 0)),
                    f"{entry.get('distance', 0)}m"
                ]

                for xi, val in zip(hx, vals):
                    img = _font(15, bold=(i == 0)).render(val, True, row_col if i == 0 else WHITE)
                    screen.blit(img, (xi, y))

        _button(screen, "Back", back_rect, back_rect.collidepoint(mouse))

        pygame.display.flip()
        clock.tick(60)


# ── Game Over Screen ──────────────────────────────────────────────────────────

def game_over_screen(screen, clock, username, score, distance, coins):
    """Финальный экран после смерти игрока"""
    board = load_leaderboard()

    # попытка найти позицию игрока
    rank = next((i + 1 for i, e in enumerate(board)
                if e.get("name") == username and e.get("score") == score), None)

    retry_rect = pygame.Rect(SCREEN_W // 2 - 220, 440, 200, 48)
    menu_rect  = pygame.Rect(SCREEN_W // 2 + 20,  440, 200, 48)

    while True:
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "menu"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if retry_rect.collidepoint(mouse):
                    return "retry"
                if menu_rect.collidepoint(mouse):
                    return "menu"

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    return "retry"
                if event.key == pygame.K_ESCAPE:
                    return "menu"

        # ── DRAW ───────────────────────────────────────────────────────
        screen.fill(BG)

        _text(screen, "GAME OVER", 52, RED, SCREEN_W // 2, 60, bold=True)
        _text(screen, username, 24, ACCENT, SCREEN_W // 2, 140)

        stats = [
            ("Score",    str(score)),
            ("Distance", f"{distance} m"),
            ("Coins",    str(coins)),
            ("Rank",     f"#{rank}" if rank else "—"),
        ]

        for i, (label, val) in enumerate(stats):
            y = 200 + i * 52
            _text(screen, label, 16, GRAY,  SCREEN_W // 2 - 60, y)
            _text(screen, val,   22, WHITE, SCREEN_W // 2 + 80,  y, bold=True)

        _button(screen, "Retry  [R]", retry_rect, retry_rect.collidepoint(mouse))
        _button(screen, "Main Menu [Esc]", menu_rect, menu_rect.collidepoint(mouse))

        pygame.display.flip()
        clock.tick(60)