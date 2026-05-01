-- ── Хранимые процедуры и функции (TSIS 1) ───────────────────────────────────
-- Расширяют процедуры из Practice 8 (НЕ дублируют их).

-- ── 1. add_phone ─────────────────────────────────────────────────────────────
-- Добавляет номер телефона к существующему контакту по имени.
CREATE OR REPLACE PROCEDURE add_phone(
    p_contact_name VARCHAR,
    p_phone        VARCHAR,
    p_type         VARCHAR DEFAULT 'mobile'
)
LANGUAGE plpgsql AS $$
DECLARE
    v_contact_id INTEGER;
BEGIN
    SELECT id INTO v_contact_id
    FROM contacts
    WHERE name ILIKE p_contact_name
    LIMIT 1;

    IF v_contact_id IS NULL THEN
        RAISE EXCEPTION 'Контакт "%" не найден', p_contact_name;
    END IF;

    INSERT INTO phones (contact_id, phone, type)
    VALUES (v_contact_id, p_phone, p_type);
END;
$$;


-- ── 2. move_to_group ─────────────────────────────────────────────────────────
-- Перемещает контакт в группу; создаёт группу, если её не существует.
CREATE OR REPLACE PROCEDURE move_to_group(
    p_contact_name VARCHAR,
    p_group_name   VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_contact_id INTEGER;
    v_group_id   INTEGER;
BEGIN
    -- Поиск контакта
    SELECT id INTO v_contact_id
    FROM contacts
    WHERE name ILIKE p_contact_name
    LIMIT 1;

    IF v_contact_id IS NULL THEN
        RAISE EXCEPTION 'Контакт "%" не найден', p_contact_name;
    END IF;

    -- Поиск или создание группы
    SELECT id INTO v_group_id FROM groups WHERE name ILIKE p_group_name LIMIT 1;
    IF v_group_id IS NULL THEN
        INSERT INTO groups (name) VALUES (p_group_name) RETURNING id INTO v_group_id;
    END IF;

    UPDATE contacts SET group_id = v_group_id WHERE id = v_contact_id;
END;
$$;


-- ── 3. search_contacts ───────────────────────────────────────────────────────
-- Полнотекстовый поиск по имени, email и ВСЕМ номерам телефонов.
-- Возвращает уникальные контакты, совпадающие с запросом.
CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
RETURNS TABLE (
    id         INTEGER,
    name       VARCHAR,
    email      VARCHAR,
    birthday   DATE,
    group_name VARCHAR,
    created_at TIMESTAMP
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT DISTINCT
        c.id,
        c.name,
        c.email,
        c.birthday,
        g.name AS group_name,
        c.created_at
    FROM contacts c
    LEFT JOIN groups g ON g.id = c.group_id
    LEFT JOIN phones p ON p.contact_id = c.id
    WHERE
        c.name  ILIKE '%' || p_query || '%'
        OR c.email ILIKE '%' || p_query || '%'
        OR p.phone ILIKE '%' || p_query || '%'
    ORDER BY c.name;
END;
$$;


-- ── 4. get_contacts_paginated (из Practice 8 — для полноты) ──────────────────
-- Возвращает страницу контактов с полной информацией.
CREATE OR REPLACE FUNCTION get_contacts_paginated(
    p_limit  INTEGER DEFAULT 10,
    p_offset INTEGER DEFAULT 0,
    p_sort   VARCHAR DEFAULT 'name'   -- 'name' | 'birthday' | 'created_at'
)
RETURNS TABLE (
    id         INTEGER,
    name       VARCHAR,
    email      VARCHAR,
    birthday   DATE,
    group_name VARCHAR,
    created_at TIMESTAMP
)
LANGUAGE plpgsql AS $$
DECLARE
    v_sort TEXT;
BEGIN
    v_sort := CASE p_sort
        WHEN 'birthday'   THEN 'c.birthday ASC NULLS LAST'
        WHEN 'created_at' THEN 'c.created_at DESC'
        ELSE 'c.name ASC'
    END;

    RETURN QUERY EXECUTE format(
        'SELECT DISTINCT c.id, c.name, c.email, c.birthday, g.name, c.created_at
         FROM contacts c
         LEFT JOIN groups g ON g.id = c.group_id
         ORDER BY %s
         LIMIT %s OFFSET %s',
        v_sort, p_limit, p_offset
    );
END;
$$;