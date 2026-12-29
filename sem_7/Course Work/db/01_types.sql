-- 01_types.sql — расширение и перечислимые типы (ENUM) БД Uply
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid() и crypt()

CREATE TYPE user_role       AS ENUM ('guest', 'user', 'admin');
CREATE TYPE goal_status     AS ENUM ('active', 'completed', 'abandoned');
CREATE TYPE roadmap_status  AS ENUM ('active', 'completed', 'archived');
CREATE TYPE task_status     AS ENUM ('not_done', 'on_review', 'done');
CREATE TYPE report_status   AS ENUM ('pending', 'approved', 'rejected');
CREATE TYPE attachment_type AS ENUM ('photo', 'video', 'url');
CREATE TYPE lobby_mode      AS ENUM ('solo', 'team');
CREATE TYPE partner_status  AS ENUM ('invited', 'active', 'ended');
CREATE TYPE checkup_period  AS ENUM ('1_day', '2_days', '3_days', '4_days', '5_days');
CREATE TYPE review_decision AS ENUM ('approved', 'rejected');
CREATE TYPE rating_reason   AS ENUM ('timely_review', 'missed_checkup', 'roadmap_completed');
