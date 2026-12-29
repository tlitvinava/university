-- 07_grants.sql — роль приложения и права доступа
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'uply_app') THEN
        CREATE ROLE uply_app LOGIN PASSWORD 'uply_app_password';
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO uply_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO uply_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO uply_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO uply_app;
GRANT EXECUTE ON ALL PROCEDURES IN SCHEMA public TO uply_app;
