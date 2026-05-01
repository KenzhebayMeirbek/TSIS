"""
persistence.py — Сохранение/загрузка таблицы рекордов и настроек в JSON файлы.
"""

import json
import os

LEADERBOARD_FILE = "leaderboard.json"
SETTINGS_FILE    = "settings.json"

DEFAULT_SETTINGS = {
    "sound":      True,
    "car_color":  [50, 180, 255],
    "difficulty": "normal",   # easy | normal | hard
}


# ── Настройки ────────────────────────────────────────────────────────────────

def load_settings() -> dict:
    # Загрузка настроек из файла
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                data = json.load(f)

            # Объединяем с дефолтными настройками (если чего-то не хватает)
            return {**DEFAULT_SETTINGS, **data}

        except Exception:
            pass

    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict):
    # Сохранение настроек
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)

    except Exception as e:
        print(f"[persistence] ошибка сохранения настроек: {e}")


# ── Таблица рекордов ─────────────────────────────────────────────────────────

def load_leaderboard() -> list:
    # Загрузка leaderboard из файла
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, list):
                return data

        except Exception:
            pass

    return []


def save_score(username: str, score: int, distance: int):
    """
    Добавляет новый результат и сохраняет топ-10 лучших игроков
    (сортировка по score по убыванию)
    """
    board = load_leaderboard()

    board.append({"name": username, "score": score, "distance": distance})

    # Сортировка по очкам
    board.sort(key=lambda x: x["score"], reverse=True)

    # Оставляем только топ-10
    board = board[:10]

    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(board, f, indent=2)

    except Exception as e:
        print(f"[persistence] ошибка сохранения leaderboard: {e}")

    return board