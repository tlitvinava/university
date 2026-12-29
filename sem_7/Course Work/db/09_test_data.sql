-- 09_test_data.sql — демонстрационные данные
-- Пароль всех демо-пользователей: demo1234
-- Предполагает чистую БД с демо-админом (admin = user_id 1).
-- Применять после reset.sql и 08_demo_admin.sql.

-- ===== Пользователи =====
INSERT INTO users (login, email, password_hash, role) VALUES
 ('alice', 'alice@example.com', '$2b$12$Ozd..HNLxdgdwn74U/m6..ONJmZl2/6qkRVxuc66V7ahI4w67.GzS', 'user'),
 ('bob',   'bob@example.com',   '$2b$12$Ozd..HNLxdgdwn74U/m6..ONJmZl2/6qkRVxuc66V7ahI4w67.GzS', 'user'),
 ('carol', 'carol@example.com', '$2b$12$Ozd..HNLxdgdwn74U/m6..ONJmZl2/6qkRVxuc66V7ahI4w67.GzS', 'user');

INSERT INTO profiles (user_id, first_name, last_name, about) VALUES
 (2, 'Алиса', 'Иванова',  'Учу английский и бегаю по утрам'),
 (3, 'Борис', 'Петров',   'Разработчик, осваиваю Python'),
 (4, 'Кира',  'Сидорова', 'Художник-любитель');

-- ===== Цели =====
INSERT INTO goals (goal_id, user_id, category_id, title, description, deadline, status) VALUES
 (1, 2, 3, 'Выучить английский до B1', 'Подготовиться к экзамену',       '2026-12-31', 'active'),
 (2, 2, 4, 'Начать бегать по утрам',   'Три пробежки в неделю',          '2026-12-15', 'active'),
 (3, 3, 2, 'Освоить Python',           'Базовый уровень для работы',     '2027-01-31', 'active'),
 (4, 4, 5, 'Научиться рисовать акварелью', 'С нуля до первых работ',      '2027-02-28', 'active');

-- ===== Роадмапы =====
INSERT INTO roadmaps (roadmap_id, goal_id, ai_model, status) VALUES
 (1, 1, 'mock', 'active'),
 (2, 2, 'mock', 'active'),
 (3, 3, 'mock', 'active'),
 (4, 4, 'mock', 'active');

-- ===== Задачи =====
INSERT INTO tasks (task_id, roadmap_id, position, title, description, status) VALUES
 -- Английский (3 задачи)
 (1, 1, 1, 'Алфавит и фонетика',   'Выучить алфавит и правила чтения', 'not_done'),
 (2, 1, 2, 'Базовая грамматика',   'Present Simple, Past Simple',     'not_done'),
 (3, 1, 3, 'Разговорная практика', 'Диалог с носителем языка',        'not_done'),
 -- Бег (4 задачи)
 (4, 2, 1, 'Купить кроссовки',     'Выбрать удобную обувь',           'not_done'),
 (5, 2, 2, 'Пробежка 1 км',        'Первая пробежка',                 'not_done'),
 (6, 2, 3, 'Пробежка 3 км',        'Увеличить дистанцию',             'not_done'),
 (7, 2, 4, 'Пробежка 5 км',        'Целевая дистанция',               'not_done'),
 -- Python (3 задачи)
 (8, 3, 1, 'Основы синтаксиса',    'Переменные, циклы, функции',      'not_done'),
 (9, 3, 2, 'ООП и модули',         'Классы, наследование',            'not_done'),
 (10, 3, 3, 'Небольшой проект',    'Написать утилиту на Python',      'not_done'),
 -- Рисование (2 задачи)
 (11, 4, 1, 'Материалы и техника', 'Кисти, бумага, базовые мазки',    'not_done'),
 (12, 4, 2, 'Первая работа',       'Нарисовать простой пейзаж',       'not_done');

-- ===== Лобби и участники =====
INSERT INTO lobbies (lobby_id, owner_id, name, mode) VALUES
 (1, 2, 'Команда А', 'team');

INSERT INTO lobby_members (lobby_id, user_id, goal_id) VALUES
 (1, 2, 1),  -- alice — английский
 (1, 3, 3),  -- bob — Python
 (1, 4, 4);  -- carol — рисование

-- ===== Напарничества =====
INSERT INTO partnerships (partnership_id, lobby_id, user_id, partner_id, checkup_period, status) VALUES
 (1, 1, 2, 3, '1_day', 'active'),   -- bob проверяет отчёты alice
 (2, 1, 3, 2, '2_days', 'active');   -- alice проверяет отчёты bob

-- ===== Отчёты =====
INSERT INTO reports (report_id, task_id, content) VALUES
 (1, 1, 'Выучил алфавит и правила чтения'),
 (2, 2, 'Разобрал Present Simple и Past Simple'),
 (3, 3, 'Провёл разговорную практику с носителем'),
 (4, 4, 'Купил кроссовки, готов к пробежкам'),          -- ожидает проверки bob
 (5, 8, 'Изучил переменные, циклы и функции');

-- Вложение к первому отчёту
INSERT INTO attachments (report_id, type, url, metadata, position) VALUES
 (1, 'url', 'https://example.com/alphabet.pdf', '{"mime":"application/pdf"}', 1);

-- ===== Проверки (триггеры начислят рейтинг и выдадут кубок) =====
-- bob одобряет все 3 отчёта по английскому -> alice получит кубок и +50 рейтинга
INSERT INTO reviews (report_id, partnership_id, decision, comment) VALUES
 (1, 1, 'approved', 'Отлично!'),
 (2, 1, 'approved', 'Хорошо'),
 (3, 1, 'approved', 'Молодец!');

-- alice одобряет отчёт bob по Python -> bob +10, задача 8 выполнена
INSERT INTO reviews (report_id, partnership_id, decision, comment) VALUES
 (5, 2, 'approved', 'Так держать!');
