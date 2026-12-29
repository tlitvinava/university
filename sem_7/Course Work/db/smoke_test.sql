-- smoke_test.sql — сквозная проверка логики БД (запускать на чистой uply)
BEGIN;

-- пользователи (пароль-заглушка)
INSERT INTO users (login, email, password_hash) VALUES
 ('alice', 'alice@example.com', 'hash_alice'),
 ('bob',   'bob@example.com',   'hash_bob');

-- цель + роадмап через функцию
INSERT INTO goals (user_id, category_id, title, description)
VALUES (1, 1, 'Выучить английский', 'Цель для теста');

SELECT fn_create_roadmap(1, 'mock', '[{"title":"Урок 1","description":"Алфавит"}]'::jsonb);

-- лобби + участники + напарничество (bob проверяет отчёты alice)
INSERT INTO lobbies (owner_id, name, mode) VALUES (1, 'Команда А', 'team');
INSERT INTO lobby_members (lobby_id, user_id, goal_id) VALUES (1, 1, 1), (1, 2, NULL);
INSERT INTO partnerships (lobby_id, user_id, partner_id, checkup_period, status)
VALUES (1, 1, 2, '1_day', 'active');

-- отчёт по задаче (задача переходит в on_review)
INSERT INTO reports (task_id, content) VALUES (1, 'Сделал первый урок');

-- проверка напарником (подтверждение)
INSERT INTO reviews (report_id, partnership_id, decision) VALUES (1, 1, 'approved');

COMMIT;

-- итоговое состояние
SELECT 'task' AS obj, status::text AS val FROM tasks WHERE task_id = 1
UNION ALL SELECT 'report', status::text FROM reports WHERE report_id = 1
UNION ALL SELECT 'roadmap', status::text FROM roadmaps WHERE roadmap_id = 1
UNION ALL SELECT 'goal', status::text FROM goals WHERE goal_id = 1;

SELECT 'cups=' || count(*) AS cups FROM cups;
SELECT 'alice_rating=' || rating AS r FROM users WHERE user_id = 1;
SELECT 'bob_rating=' || rating AS r FROM users WHERE user_id = 2;

SELECT reason::text || ':' || delta AS rating_events FROM rating_events ORDER BY rating_event_id;
SELECT et.code || ' -> ' || ae.entity_name || '#' || ae.entity_id AS audit
FROM audit_events ae JOIN event_types et ON et.event_type_id = ae.event_type_id
ORDER BY ae.audit_event_id;
