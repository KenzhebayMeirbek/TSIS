# db.py — интеграция с PostgreSQL / psycopg2

import psycopg2
from psycopg2 import sql
from datetime import datetime

# ── Параметры подключения ─────────────────────────────────────────────────────
DB_CONFIG = dict(
    host="localhost",
    port=5432,
    dbname="snake_game",
    user="meir",
    password="",
)


def _connect():
    return psycopg2.connect(**DB_CONFIG)


# ── Создание структуры базы данных ────────────────────────────────────────────
def init_db():
    """Создает таблицы, если они еще не существуют."""
    ddl = """
    CREATE TABLE IF NOT EXISTS players (
        id       SERIAL PRIMARY KEY,
        username VARCHAR(50) UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS game_sessions (
        id            SERIAL PRIMARY KEY,
        player_id     INTEGER REFERENCES players(id),
        score         INTEGER   NOT NULL,
        level_reached INTEGER   NOT NULL,
        played_at     TIMESTAMP DEFAULT NOW()
    );
    """
    try:
        conn = _connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(ddl)
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] init_db error: {e}")
        return False


# ── Работа с игроками ─────────────────────────────────────────────────────────
def get_or_create_player(username: str) -> int | None:
    """Возвращает id игрока, создавая запись при необходимости."""
    try:
        conn = _connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO players (username) VALUES (%s) "
                    "ON CONFLICT (username) DO NOTHING",
                    (username,),
                )
                cur.execute(
                    "SELECT id FROM players WHERE username = %s", (username,)
                )
                row = cur.fetchone()
        conn.close()
        return row[0] if row else None
    except Exception as e:
        print(f"[DB] get_or_create_player error: {e}")
        return None


# ── Работа с игровыми сессиями ────────────────────────────────────────────────
def save_session(username: str, score: int, level_reached: int) -> bool:
    """Сохраняет завершённую игровую сессию."""
    try:
        player_id = get_or_create_player(username)
        if player_id is None:
            return False

        conn = _connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO game_sessions (player_id, score, level_reached) "
                    "VALUES (%s, %s, %s)",
                    (player_id, score, level_reached),
                )

        conn.close()
        return True

    except Exception as e:
        print(f"[DB] save_session error: {e}")
        return False


def get_personal_best(username: str) -> int:
    """Возвращает лучший результат игрока за всё время (0 если нет данных)."""
    try:
        conn = _connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COALESCE(MAX(gs.score), 0)
                    FROM game_sessions gs
                    JOIN players p ON p.id = gs.player_id
                    WHERE p.username = %s
                    """,
                    (username,),
                )
                row = cur.fetchone()

        conn.close()
        return row[0] if row else 0

    except Exception as e:
        print(f"[DB] get_personal_best error: {e}")
        return 0


def get_leaderboard(limit: int = 10):
    """
    Возвращает список кортежей:
    (место, username, score, level_reached, played_at)
    """
    try:
        conn = _connect()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        ROW_NUMBER() OVER (ORDER BY gs.score DESC) AS rank,
                        p.username,
                        gs.score,
                        gs.level_reached,
                        gs.played_at
                    FROM game_sessions gs
                    JOIN players p ON p.id = gs.player_id
                    ORDER BY gs.score DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                rows = cur.fetchall()

        conn.close()
        return rows

    except Exception as e:
        print(f"[DB] get_leaderboard error: {e}")
        return []