-- 03_indexes.sql — индексы (B-tree по умолчанию)
CREATE INDEX idx_goals_user           ON goals (user_id);
CREATE INDEX idx_goals_category       ON goals (category_id);
CREATE INDEX idx_roadmaps_goal        ON roadmaps (goal_id);
CREATE UNIQUE INDEX uq_roadmaps_active_per_goal ON roadmaps (goal_id) WHERE status = 'active';
CREATE INDEX idx_tasks_roadmap_status ON tasks (roadmap_id, status);
CREATE INDEX idx_reports_task         ON reports (task_id);
CREATE INDEX idx_reports_pending      ON reports (submitted_at) WHERE status = 'pending';
CREATE INDEX idx_attachments_report   ON attachments (report_id);
CREATE INDEX idx_lobby_members_user   ON lobby_members (user_id);
CREATE INDEX idx_partnerships_partner ON partnerships (partner_id);
CREATE INDEX idx_partnerships_checkup ON partnerships (next_checkup_at) WHERE status = 'active';
CREATE INDEX idx_reviews_partnership  ON reviews (partnership_id);
CREATE INDEX idx_rating_events_user   ON rating_events (user_id, created_at);
CREATE INDEX idx_users_rating         ON users (rating DESC);
CREATE INDEX idx_audit_user_time      ON audit_events (user_id, created_at);
CREATE INDEX idx_audit_entity         ON audit_events (entity_name, entity_id);
