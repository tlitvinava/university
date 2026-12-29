-- 10_sync_sequences.sql — синхронизация последовательностей с фактическими данными
-- Тестовые данные (09) вставлены с явными id, поэтому последовательности
-- нужно привести к MAX(id), иначе новые INSERT конфликтуют по первичному ключу.
-- Выполнять ПОСЛЕ 09_test_data.sql (идемпотентно — можно запускать повторно).

SELECT setval(pg_get_serial_sequence('users', 'user_id'), (SELECT MAX(user_id) FROM users));
SELECT setval(pg_get_serial_sequence('goals', 'goal_id'), (SELECT MAX(goal_id) FROM goals));
SELECT setval(pg_get_serial_sequence('roadmaps', 'roadmap_id'), (SELECT MAX(roadmap_id) FROM roadmaps));
SELECT setval(pg_get_serial_sequence('tasks', 'task_id'), (SELECT MAX(task_id) FROM tasks));
SELECT setval(pg_get_serial_sequence('reports', 'report_id'), (SELECT MAX(report_id) FROM reports));
SELECT setval(pg_get_serial_sequence('attachments', 'attachment_id'), (SELECT MAX(attachment_id) FROM attachments));
SELECT setval(pg_get_serial_sequence('lobbies', 'lobby_id'), (SELECT MAX(lobby_id) FROM lobbies));
SELECT setval(pg_get_serial_sequence('partnerships', 'partnership_id'), (SELECT MAX(partnership_id) FROM partnerships));
SELECT setval(pg_get_serial_sequence('reviews', 'review_id'), (SELECT MAX(review_id) FROM reviews));
SELECT setval(pg_get_serial_sequence('rating_events', 'rating_event_id'), (SELECT MAX(rating_event_id) FROM rating_events));
SELECT setval(pg_get_serial_sequence('cups', 'cup_id'), (SELECT MAX(cup_id) FROM cups));
SELECT setval(pg_get_serial_sequence('audit_events', 'audit_event_id'), (SELECT MAX(audit_event_id) FROM audit_events));
SELECT setval(pg_get_serial_sequence('event_types', 'event_type_id'), (SELECT MAX(event_type_id) FROM event_types));
SELECT setval(pg_get_serial_sequence('goal_categories', 'category_id'), (SELECT MAX(category_id) FROM goal_categories));
