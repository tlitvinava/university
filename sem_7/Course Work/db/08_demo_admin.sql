-- 08_demo_admin.sql — демо-учётная запись администратора
-- Логин: admin, Пароль: admin123
INSERT INTO users (login, email, password_hash, role) VALUES
 ('admin', 'admin@uply.local', '$2b$12$ypvk3SDP8MkaGPd1fO5orOq3YFoIzuLvoZoKYVB0XYNAuV/gRISmS', 'admin');

INSERT INTO profiles (user_id) SELECT user_id FROM users WHERE login = 'admin';
