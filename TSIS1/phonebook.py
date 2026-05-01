"""
PhoneBook — TSIS 1
Расширенное управление контактами с группами, несколькими телефонами, email,
днем рождения, импортом/экспортом JSON и расширенным поиском/фильтрацией.
"""

import csv
import json
import sys
from datetime import date, datetime
from connect import get_connection


# ── Вспомогательные функции ──────────────────────────────────────────────────

def _fmt_date(d):
    return d.strftime("%Y-%m-%d") if d else "—"


def _fmt_contact(row, phones=None):
    """Красивый вывод одного контакта."""
    print(f"\n  ID       : {row['id']}")
    print(f"  Имя      : {row['name']}")
    print(f"  Email    : {row.get('email') or '—'}")
    print(f"  День рожд: {_fmt_date(row.get('birthday'))}")
    print(f"  Группа   : {row.get('group_name') or '—'}")
    if phones:
        for p in phones:
            print(f"  Телефон  : {p['phone']}  [{p['type']}]")
    print(f"  Добавлен : {_fmt_date(row.get('created_at'))}")


def _get_phones(conn, contact_id):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT phone, type FROM phones WHERE contact_id = %s ORDER BY id",
            (contact_id,)
        )
        rows = cur.fetchall()
    return [{"phone": r[0], "type": r[1]} for r in rows]


def _row_to_dict(cur, row):
    cols = [d[0] for d in cur.description]
    return dict(zip(cols, row))


# ── 3.1 Операции расширенной схемы ───────────────────────────────────────────

def add_contact(conn):
    print("\n── Добавить контакт ──")
    name = input("Имя: ").strip()
    if not name:
        print("Имя не может быть пустым.")
        return

    email    = input("Email (необязательно): ").strip() or None
    birthday = input("Дата рождения YYYY-MM-DD (необязательно): ").strip() or None
    group    = input("Группа (Family/Work/Friend/Other или новая): ").strip() or None

    group_id = None
    if group:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM groups WHERE name ILIKE %s", (group,))
            row = cur.fetchone()
            if row:
                group_id = row[0]
            else:
                cur.execute("INSERT INTO groups (name) VALUES (%s) RETURNING id", (group,))
                group_id = cur.fetchone()[0]

    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO contacts (name, email, birthday, group_id)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                (name, email, birthday, group_id)
            )
            contact_id = cur.fetchone()[0]
        conn.commit()
        print(f"Контакт сохранён (id={contact_id}).")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")
        return

    # Добавление телефонов
    while True:
        phone = input("Добавить номер (Enter чтобы пропустить): ").strip()
        if not phone:
            break
        ptype = input("Тип [home/work/mobile] (по умолчанию mobile): ").strip() or "mobile"
        if ptype not in ("home", "work", "mobile"):
            ptype = "mobile"
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO phones (contact_id, phone, type) VALUES (%s, %s, %s)",
                    (contact_id, phone, ptype)
                )
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"Ошибка телефона: {e}")


# ── 3.2 Расширенный поиск и фильтрация ───────────────────────────────────────

def search_contacts(conn):
    print("\n── Поиск контактов ──")
    query = input("Поиск (имя / email / телефон): ").strip()
    if not query:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM search_contacts(%s)", (query,))
        rows = cur.fetchall()
        if not rows:
            print("Ничего не найдено.")
            return
        for row in rows:
            d = _row_to_dict(cur, row)
            phones = _get_phones(conn, d["id"])
            _fmt_contact(d, phones)
    print()


def filter_by_group(conn):
    print("\n── Фильтр по группе ──")
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM groups ORDER BY name")
        groups = cur.fetchall()
    if not groups:
        print("Группы не найдены.")
        return
    print("Группы:")
    for g in groups:
        print(f"  {g[0]}. {g[1]}")
    choice = input("Введите имя группы: ").strip()
    sort_by = _ask_sort()

    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT c.id, c.name, c.email, c.birthday, g.name AS group_name, c.created_at
                FROM contacts c
                LEFT JOIN groups g ON g.id = c.group_id
                WHERE g.name ILIKE %s
                ORDER BY {sort_by}""",
            (choice,)
        )
        rows = cur.fetchall()
        if not rows:
            print("В этой группе нет контактов.")
            return
        for row in rows:
            d = _row_to_dict(cur, row)
            phones = _get_phones(conn, d["id"])
            _fmt_contact(d, phones)
    print()


def search_by_email(conn):
    print("\n── Поиск по email ──")
    query = input("Часть email: ").strip()
    if not query:
        return
    with conn.cursor() as cur:
        cur.execute(
            """SELECT c.id, c.name, c.email, c.birthday, g.name AS group_name, c.created_at
               FROM contacts c
               LEFT JOIN groups g ON g.id = c.group_id
               WHERE c.email ILIKE %s
               ORDER BY c.name""",
            (f"%{query}%",)
        )
        rows = cur.fetchall()
        if not rows:
            print("Ничего не найдено.")
            return
        for row in rows:
            d = _row_to_dict(cur, row)
            phones = _get_phones(conn, d["id"])
            _fmt_contact(d, phones)
    print()


def _ask_sort():
    print("Сортировка: [1] имя  [2] дата рождения  [3] дата добавления")
    choice = input("Выбор (по умолчанию 1): ").strip()
    return {
        "2": "c.birthday ASC NULLS LAST",
        "3": "c.created_at DESC",
    }.get(choice, "c.name ASC")


def paginated_browse(conn):
    """Просмотр контактов с пагинацией."""
    print("\n── Просмотр контактов ──")
    sort_by = _ask_sort()
    page_size = 5
    offset = 0

    while True:
        with conn.cursor() as cur:
            cur.execute(
                f"""SELECT c.id, c.name, c.email, c.birthday, g.name AS group_name, c.created_at
                    FROM contacts c
                    LEFT JOIN groups g ON g.id = c.group_id
                    ORDER BY {sort_by}
                    LIMIT %s OFFSET %s""",
                (page_size, offset)
            )
            rows = cur.fetchall()

        if not rows and offset == 0:
            print("Контактов нет.")
            return

        for row in rows:
            d = _row_to_dict(cur, row)
            phones = _get_phones(conn, d["id"])
            _fmt_contact(d, phones)

        page_num = offset // page_size + 1
        print(f"\n  ── Страница {page_num} ──")
        nav = input("  [n] дальше  [p] назад  [q] выход: ").strip().lower()
        if nav == "q":
            break
        elif nav == "n":
            if len(rows) < page_size:
                print("Последняя страница.")
            else:
                offset += page_size
        elif nav == "p":
            offset = max(0, offset - page_size)


# ── 3.3 Импорт / Экспорт ───────────────────────────────────────────────────────

def export_json(conn):
    print("\n── Экспорт в JSON ──")
    filename = input("Имя файла (по умолчанию: contacts_export.json): ").strip() or "contacts_export.json"

    with conn.cursor() as cur:
        cur.execute(
            """SELECT c.id, c.name, c.email, c.birthday::TEXT, g.name AS group_name, c.created_at::TEXT
               FROM contacts c
               LEFT JOIN groups g ON g.id = c.group_id
               ORDER BY c.name"""
        )
        contacts = [_row_to_dict(cur, row) for row in cur.fetchall()]

    for c in contacts:
        c["phones"] = _get_phones(conn, c["id"])

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(contacts, f, ensure_ascii=False, indent=2, default=str)

    print(f"Экспортировано {len(contacts)} контактов в '{filename}'.")


def import_json(conn):
    print("\n── Импорт из JSON ──")
    filename = input("Имя файла: ").strip()
    try:
        with open(filename, encoding="utf-8") as f:
            contacts = json.load(f)
    except FileNotFoundError:
        print("Файл не найден.")
        return
    except json.JSONDecodeError as e:
        print(f"Ошибка JSON: {e}")
        return

    imported = skipped = overwritten = 0

    for c in contacts:
        name = c.get("name", "").strip()
        if not name:
            continue

        with conn.cursor() as cur:
            cur.execute("SELECT id FROM contacts WHERE name = %s", (name,))
            existing = cur.fetchone()

        if existing:
            action = input(f"Дубликат '{name}' — [s] пропустить или [o] перезаписать? ").strip().lower()
            if action != "o":
                skipped += 1
                continue

            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """UPDATE contacts SET email=%s, birthday=%s
                           WHERE id=%s""",
                        (c.get("email"), c.get("birthday"), existing[0])
                    )
                    cur.execute("DELETE FROM phones WHERE contact_id=%s", (existing[0],))
                    for p in c.get("phones", []):
                        cur.execute(
                            "INSERT INTO phones (contact_id, phone, type) VALUES (%s,%s,%s)",
                            (existing[0], p["phone"], p.get("type", "mobile"))
                        )
                conn.commit()
                overwritten += 1
            except Exception as e:
                conn.rollback()
                print(f"  Ошибка обновления '{name}': {e}")
        else:
            group_id = None
            gname = c.get("group_name")
            if gname:
                with conn.cursor() as cur:
                    cur.execute("SELECT id FROM groups WHERE name ILIKE %s", (gname,))
                    row = cur.fetchone()
                    if row:
                        group_id = row[0]
                    else:
                        cur.execute("INSERT INTO groups (name) VALUES (%s) RETURNING id", (gname,))
                        group_id = cur.fetchone()[0]

            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """INSERT INTO contacts (name, email, birthday, group_id)
                           VALUES (%s,%s,%s,%s) RETURNING id""",
                        (name, c.get("email"), c.get("birthday"), group_id)
                    )
                    contact_id = cur.fetchone()[0]
                    for p in c.get("phones", []):
                        cur.execute(
                            "INSERT INTO phones (contact_id, phone, type) VALUES (%s,%s,%s)",
                            (contact_id, p["phone"], p.get("type", "mobile"))
                        )
                conn.commit()
                imported += 1
            except Exception as e:
                conn.rollback()
                print(f"  Ошибка импорта '{name}': {e}")

    print(f"Готово. Импортировано: {imported}, перезаписано: {overwritten}, пропущено: {skipped}.")


def import_csv(conn):
    """Импорт CSV с поддержкой email, даты рождения, группы и типа телефона."""
    print("\n── Импорт из CSV ──")
    filename = input("Имя файла (по умолчанию: contacts.csv): ").strip() or "contacts.csv"

    try:
        with open(filename, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except FileNotFoundError:
        print("Файл не найден.")
        return

    imported = errors = 0
    for row in rows:
        name  = row.get("name", "").strip()
        phone = row.get("phone", "").strip()
        if not name:
            continue

        email    = row.get("email", "").strip() or None
        birthday = row.get("birthday", "").strip() or None
        gname    = row.get("group", "").strip() or None
        ptype    = row.get("phone_type", "mobile").strip() or "mobile"

        group_id = None
        if gname:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM groups WHERE name ILIKE %s", (gname,))
                g = cur.fetchone()
                if g:
                    group_id = g[0]
                else:
                    cur.execute("INSERT INTO groups (name) VALUES (%s) RETURNING id", (gname,))
                    group_id = cur.fetchone()[0]

        try:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO contacts (name, email, birthday, group_id)
                       VALUES (%s,%s,%s,%s)
                       ON CONFLICT (name) DO UPDATE
                           SET email=EXCLUDED.email,
                               birthday=EXCLUDED.birthday,
                               group_id=EXCLUDED.group_id
                       RETURNING id""",
                    (name, email, birthday, group_id)
                )
                contact_id = cur.fetchone()[0]
                if phone:
                    cur.execute(
                        "INSERT INTO phones (contact_id, phone, type) VALUES (%s,%s,%s)",
                        (contact_id, phone, ptype)
                    )
            conn.commit()
            imported += 1
        except Exception as e:
            conn.rollback()
            errors += 1
            print(f"  Ошибка у '{name}': {e}")

    print(f"Импорт CSV завершён. Добавлено/обновлено: {imported}, ошибок: {errors}.")


# ── 3.4 Обёртки хранимых процедур ─────────────────────────────────────────────

def call_add_phone(conn):
    print("\n── Добавить телефон к контакту ──")
    name  = input("Имя контакта: ").strip()
    phone = input("Номер телефона: ").strip()
    ptype = input("Тип [home/work/mobile] (по умолчанию mobile): ").strip() or "mobile"
    try:
        with conn.cursor() as cur:
            cur.execute("CALL add_phone(%s, %s, %s)", (name, phone, ptype))
        conn.commit()
        print("Телефон добавлен.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")


def call_move_to_group(conn):
    print("\n── Переместить контакт в группу ──")
    name  = input("Имя контакта: ").strip()
    group = input("Имя группы: ").strip()
    try:
        with conn.cursor() as cur:
            cur.execute("CALL move_to_group(%s, %s)", (name, group))
        conn.commit()
        print(f"Контакт перемещён в '{group}'.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")


# ── Удаление и обновление ─────────────────────────────────────────────────────

def delete_contact(conn):
    print("\n── Удалить контакт ──")
    name = input("Имя контакта для удаления: ").strip()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM contacts WHERE name ILIKE %s RETURNING id", (name,))
            deleted = cur.fetchone()
        conn.commit()
        if deleted:
            print("Контакт удалён (телефоны удалены автоматически).")
        else:
            print("Контакт не найден.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")


def update_contact(conn):
    print("\n── Обновить контакт ──")
    name = input("Имя контакта: ").strip()
    with conn.cursor() as cur:
        cur.execute("SELECT id, name, email, birthday FROM contacts WHERE name ILIKE %s", (name,))
        row = cur.fetchone()
    if not row:
        print("Контакт не найден.")
        return

    cid, cname, cemail, cbday = row
    print(f"Текущее — имя: {cname}, email: {cemail or '—'}, дата рождения: {_fmt_date(cbday)}")

    new_name  = input(f"Новое имя (Enter чтобы оставить '{cname}'): ").strip() or cname
    new_email = input(f"Новый email (Enter чтобы оставить '{cemail or ''}'): ").strip() or cemail
    new_bday  = input(f"Новая дата рождения (Enter чтобы оставить '{_fmt_date(cbday)}'): ").strip() or cbday

    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE contacts SET name=%s, email=%s, birthday=%s WHERE id=%s",
                (new_name, new_email or None, new_bday or None, cid)
            )
        conn.commit()
        print("Контакт обновлён.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")


# ── Главное меню ─────────────────────────────────────────────────────────────

MENU = """
        Телефонная книга          

  1. Добавить контакт                      
  2. Поиск (имя / email / телефон)         
  3. Фильтр по группе                      
  4. Поиск по email                        
  5. Просмотр (с пагинацией)              
  6. Добавить телефон                     
  7. Переместить в группу                 
  8. Обновить контакт                    
  9. Удалить контакт                     
  10. Экспорт в JSON                      
  11. Импорт из JSON                      
  12. Импорт из CSV                       
  0. Выход                               
"""


ACTIONS = {
    "1": add_contact,
    "2": search_contacts,
    "3": filter_by_group,
    "4": search_by_email,
    "5": paginated_browse,
    "6": call_add_phone,
    "7": call_move_to_group,
    "8": update_contact,
    "9": delete_contact,
    "10": export_json,
    "11": import_json,
    "12": import_csv,
}


def main():
    try:
        conn = get_connection()
    except Exception as e:
        print(f"Не удалось подключиться к базе данных: {e}")
        sys.exit(1)

    print("Подключение к PostgreSQL установлено.")

    while True:
        print(MENU)
        choice = input("Выбор: ").strip()
        if choice == "0":
            print("Выход...")
            break
        action = ACTIONS.get(choice)
        if action:
            action(conn)
        else:
            print("Неизвестная команда.")

    conn.close()


if __name__ == "__main__":
    main()