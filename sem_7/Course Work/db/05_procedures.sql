-- 05_procedures.sql — хранимые процедуры и функции бизнес-логики

-- Атомарное создание роадмапа из ответа ИИ (массив задач в формате JSONB).
-- Реализовано как функция, чтобы приложение могло получить новый roadmap_id
-- через asyncpg (CALL с INOUT-параметром неудобно читать из драйвера).
CREATE OR REPLACE FUNCTION fn_create_roadmap(p_goal_id BIGINT, p_ai_model VARCHAR, p_tasks JSONB)
RETURNS BIGINT
LANGUAGE plpgsql AS $$
DECLARE
    v_roadmap_id BIGINT;
    v_user       BIGINT;
BEGIN
    -- архивируем предыдущий активный роадмап, если он есть
    UPDATE roadmaps SET status = 'archived' WHERE goal_id = p_goal_id AND status = 'active';

    INSERT INTO roadmaps (goal_id, ai_model) VALUES (p_goal_id, p_ai_model)
    RETURNING roadmap_id INTO v_roadmap_id;

    INSERT INTO tasks (roadmap_id, position, title, description, due_date)
    SELECT v_roadmap_id, (t.ord)::SMALLINT, t.item->>'title', t.item->>'description',
           NULLIF(t.item->>'due_date', '')::DATE
      FROM jsonb_array_elements(p_tasks) WITH ORDINALITY AS t(item, ord);

    SELECT user_id INTO v_user FROM goals WHERE goal_id = p_goal_id;
    PERFORM fn_write_audit('ROADMAP_CREATED', v_user, 'roadmaps', v_roadmap_id, NULL,
                           jsonb_build_object('goal_id', p_goal_id, 'tasks', jsonb_array_length(p_tasks)));
    RETURN v_roadmap_id;
END;
$$;

-- Изменение порядка задачи в роадмапе (без временного нарушения уникальности)
CREATE OR REPLACE PROCEDURE sp_move_task(p_task_id BIGINT, p_new_position SMALLINT)
LANGUAGE plpgsql AS $$
DECLARE v_roadmap BIGINT; v_old SMALLINT;
BEGIN
    SET CONSTRAINTS uq_tasks_position DEFERRED;

    SELECT roadmap_id, position INTO v_roadmap, v_old FROM tasks WHERE task_id = p_task_id;

    IF p_new_position < v_old THEN
        UPDATE tasks SET position = position + 1
         WHERE roadmap_id = v_roadmap AND position >= p_new_position AND position < v_old;
    ELSIF p_new_position > v_old THEN
        UPDATE tasks SET position = position - 1
         WHERE roadmap_id = v_roadmap AND position <= p_new_position AND position > v_old;
    END IF;

    UPDATE tasks SET position = p_new_position WHERE task_id = p_task_id;
END;
$$;

-- Обработка истёкших чекапов (вызывается планировщиком серверной части)
CREATE OR REPLACE PROCEDURE sp_process_checkups()
LANGUAGE plpgsql AS $$
DECLARE p RECORD; v_unchecked INTEGER;
BEGIN
    FOR p IN SELECT * FROM partnerships
              WHERE status = 'active' AND next_checkup_at <= now()
              FOR UPDATE
    LOOP
        -- есть ли отчёты напарника, отправленные до окончания чекапа и не проверенные
        SELECT count(*) INTO v_unchecked
          FROM reports r
          JOIN tasks t    ON t.task_id = r.task_id
          JOIN roadmaps m ON m.roadmap_id = t.roadmap_id
          JOIN goals g    ON g.goal_id = m.goal_id
         WHERE g.user_id = p.user_id
           AND r.status = 'pending'
           AND r.submitted_at <= p.next_checkup_at;

        IF v_unchecked > 0 THEN
            INSERT INTO rating_events (user_id, partnership_id, delta, reason)
            VALUES (p.partner_id, p.partnership_id, -5, 'missed_checkup');
            PERFORM fn_write_audit('CHECKUP_MISSED', p.partner_id, 'partnerships', p.partnership_id,
                                   NULL, jsonb_build_object('unchecked_reports', v_unchecked));
        END IF;

        UPDATE partnerships
           SET next_checkup_at = next_checkup_at
                                 + make_interval(days => split_part(checkup_period::text, '_', 1)::INT)
         WHERE partnership_id = p.partnership_id;
    END LOOP;
END;
$$;
