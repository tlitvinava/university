-- 06_seed.sql — начальное заполнение справочников
INSERT INTO event_types (code, description) VALUES
 ('USER_REGISTERED',  'Регистрация пользователя'),
 ('USER_LOGIN',       'Вход в систему'),
 ('USER_UPDATED',     'Изменение учётных данных пользователя'),
 ('ROADMAP_CREATED',  'Создание роадмапа'),
 ('REPORT_SUBMITTED', 'Отправка отчёта'),
 ('REPORT_REVIEWED',  'Проверка отчёта напарником'),
 ('CHECKUP_MISSED',   'Пропуск чекапа'),
 ('CUP_AWARDED',      'Начисление кубка');

INSERT INTO goal_categories (name) VALUES
 ('Образование'), ('Карьера'), ('Иностранные языки'), ('Спорт и здоровье'),
 ('Творчество'), ('Финансы'), ('Другое');
