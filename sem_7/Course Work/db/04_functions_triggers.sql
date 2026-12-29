-- 04_functions_triggers.sql — функции и триггеры

-- Автоматическое обновление поля updated_at
CREATE OR REPLACE FUNCTION fn_set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at    BEFORE UPDATE ON users    FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_profiles_updated_at BEFORE UPDATE ON profiles FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_goals_updated_at    BEFORE UPDATE ON goals    FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();

-- Универсальная запись события аудита
CREATE OR REPLACE FUNCTION fn_write_audit(p_code VARCHAR, p_user BIGINT, p_entity VARCHAR,
                                          p_entity_id BIGINT, p_old JSONB, p_new JSONB)
RETURNS void AS $$
BEGIN
    INSERT INTO audit_events (event_type_id, user_id, entity_name, entity_id, old_data, new_data)
    SELECT event_type_id, p_user, p_entity, p_entity_id, p_old, p_new
    FROM event_types WHERE code = p_code;
END;
$$ LANGUAGE plpgsql;

-- Отправка отчёта: задача переводится в статус «на проверке»
CREATE OR REPLACE FUNCTION fn_report_after_insert() RETURNS trigger AS $$
DECLARE v_user BIGINT;
BEGIN
    UPDATE tasks SET status = 'on_review' WHERE task_id = NEW.task_id;
    SELECT g.user_id INTO v_user
      FROM tasks t JOIN roadmaps r ON r.roadmap_id = t.roadmap_id
                   JOIN goals g    ON g.goal_id = r.goal_id
     WHERE t.task_id = NEW.task_id;
    PERFORM fn_write_audit('REPORT_SUBMITTED', v_user, 'reports', NEW.report_id, NULL, to_jsonb(NEW));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_report_after_insert AFTER INSERT ON reports
    FOR EACH ROW EXECUTE FUNCTION fn_report_after_insert();

-- Проверка отчёта напарником: смена статусов и начисление рейтинга за своевременную проверку
CREATE OR REPLACE FUNCTION fn_review_after_insert() RETURNS trigger AS $$
DECLARE
    v_task    BIGINT;
    v_partner BIGINT;
    v_next    TIMESTAMPTZ;
BEGIN
    SELECT task_id INTO v_task FROM reports WHERE report_id = NEW.report_id;
    SELECT partner_id, next_checkup_at INTO v_partner, v_next
      FROM partnerships WHERE partnership_id = NEW.partnership_id;

    IF NEW.decision = 'approved' THEN
        UPDATE reports SET status = 'approved' WHERE report_id = NEW.report_id;
        UPDATE tasks   SET status = 'done', completed_at = now() WHERE task_id = v_task;
    ELSE
        UPDATE reports SET status = 'rejected' WHERE report_id = NEW.report_id;
        UPDATE tasks   SET status = 'not_done' WHERE task_id = v_task;
    END IF;

    IF NEW.reviewed_at <= v_next THEN
        INSERT INTO rating_events (user_id, partnership_id, delta, reason)
        VALUES (v_partner, NEW.partnership_id, 10, 'timely_review');
    END IF;

    PERFORM fn_write_audit('REPORT_REVIEWED', v_partner, 'reviews', NEW.review_id, NULL, to_jsonb(NEW));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_review_after_insert AFTER INSERT ON reviews
    FOR EACH ROW EXECUTE FUNCTION fn_review_after_insert();

-- Применение события рейтинга к агрегированному значению users.rating
CREATE OR REPLACE FUNCTION fn_rating_event_apply() RETURNS trigger AS $$
BEGIN
    UPDATE users SET rating = GREATEST(rating + NEW.delta, 0) WHERE user_id = NEW.user_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_rating_event_apply AFTER INSERT ON rating_events
    FOR EACH ROW EXECUTE FUNCTION fn_rating_event_apply();

-- Завершение роадмапа и выдача кубка, когда выполнены все задачи
CREATE OR REPLACE FUNCTION fn_task_check_roadmap_done() RETURNS trigger AS $$
DECLARE
    v_left  INTEGER;
    v_goal  BIGINT;
    v_user  BIGINT;
    v_title VARCHAR(200);
BEGIN
    IF NEW.status = 'done' AND OLD.status IS DISTINCT FROM 'done' THEN
        SELECT count(*) INTO v_left FROM tasks
         WHERE roadmap_id = NEW.roadmap_id AND status <> 'done';
        IF v_left = 0 THEN
            UPDATE roadmaps SET status = 'completed', completed_at = now()
             WHERE roadmap_id = NEW.roadmap_id
             RETURNING goal_id INTO v_goal;
            UPDATE goals SET status = 'completed' WHERE goal_id = v_goal
             RETURNING user_id, title INTO v_user, v_title;
            INSERT INTO cups (roadmap_id, title) VALUES (NEW.roadmap_id, 'Цель достигнута: ' || v_title)
            ON CONFLICT (roadmap_id) DO NOTHING;
            INSERT INTO rating_events (user_id, delta, reason) VALUES (v_user, 50, 'roadmap_completed');
            PERFORM fn_write_audit('CUP_AWARDED', v_user, 'roadmaps', NEW.roadmap_id, NULL,
                                   jsonb_build_object('goal_id', v_goal));
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_task_check_roadmap_done AFTER UPDATE OF status ON tasks
    FOR EACH ROW EXECUTE FUNCTION fn_task_check_roadmap_done();

-- Аудит изменения учётных данных пользователя (состояние «до» и «после» в JSONB)
CREATE OR REPLACE FUNCTION fn_audit_users() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        PERFORM fn_write_audit('USER_REGISTERED', NEW.user_id, 'users', NEW.user_id, NULL,
                               to_jsonb(NEW) - 'password_hash');
    ELSIF NEW.role IS DISTINCT FROM OLD.role OR NEW.is_active IS DISTINCT FROM OLD.is_active
          OR NEW.email IS DISTINCT FROM OLD.email THEN
        PERFORM fn_write_audit('USER_UPDATED', NEW.user_id, 'users', NEW.user_id,
                               to_jsonb(OLD) - 'password_hash', to_jsonb(NEW) - 'password_hash');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_users AFTER INSERT OR UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION fn_audit_users();

-- Прогресс роадмапа в процентах
CREATE OR REPLACE FUNCTION fn_roadmap_progress(p_roadmap_id BIGINT) RETURNS NUMERIC AS $$
    SELECT COALESCE(round(100.0 * count(*) FILTER (WHERE status = 'done') / NULLIF(count(*), 0), 1), 0)
      FROM tasks WHERE roadmap_id = p_roadmap_id;
$$ LANGUAGE sql STABLE;

-- Данные для итогового отчёта (альбома достижений)
CREATE OR REPLACE FUNCTION fn_roadmap_album(p_roadmap_id BIGINT)
RETURNS TABLE (task_position SMALLINT, task_title VARCHAR, completed_at TIMESTAMPTZ,
               report_text TEXT, attachments JSONB) AS $$
    SELECT t.position, t.title, t.completed_at, r.content,
           COALESCE(jsonb_agg(jsonb_build_object('type', a.type, 'url', a.url) ORDER BY a.position)
                    FILTER (WHERE a.attachment_id IS NOT NULL), '[]'::jsonb)
      FROM tasks t
      JOIN reports r ON r.task_id = t.task_id AND r.status = 'approved'
      LEFT JOIN attachments a ON a.report_id = r.report_id
     WHERE t.roadmap_id = p_roadmap_id
     GROUP BY t.position, t.title, t.completed_at, r.content
     ORDER BY t.position;
$$ LANGUAGE sql STABLE;

-- Популярность категорий целей
CREATE OR REPLACE FUNCTION fn_goal_popularity()
RETURNS TABLE (category VARCHAR, goals_total BIGINT, goals_completed BIGINT) AS $$
    SELECT c.name, count(g.goal_id), count(g.goal_id) FILTER (WHERE g.status = 'completed')
      FROM goal_categories c LEFT JOIN goals g ON g.category_id = c.category_id
     GROUP BY c.name
     ORDER BY 2 DESC;
$$ LANGUAGE sql STABLE;
