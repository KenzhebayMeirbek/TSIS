# settings.py — Загрузка / сохранение пользовательских настроек из settings.json

import json
import os

SETTINGS_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "snake_color": [0, 200, 0],   # RGB
    "grid_overlay": True,
    "sound": False,               # звук выключен по умолчанию (без необходимости ассетов)
}


def load_settings() -> dict:
    # Загрузка настроек из файла
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)

            # Добавление отсутствующих параметров из дефолтных значений
            for k, v in DEFAULT_SETTINGS.items():
                data.setdefault(k, v)

            return data

        except Exception:
            pass

    # Если файла нет или ошибка — возвращаем стандартные настройки
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict) -> None:
    # Сохранение настроек в файл
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=2)

    except Exception as e:
        print(f"[Settings] ошибка сохранения: {e}")