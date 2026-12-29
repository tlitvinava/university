-- 02_tables.sql — таблицы БД Uply

CREATE TABLE users (
    user_id        BIGSERIAL    PRIMARY KEY,
    public_id      UUID         NOT NULL DEFAULT gen_random_uuid() UNIQUE,
    login          VARCHAR(50)  NOT NULL UNIQUE,
    email          VARCHAR(255) NOT NULL UNIQUE,
    phone          VARCHAR(20)  UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role           user_role    NOT NULL DEFAULT 'user',
    rating         INTEGER      NOT NULL DEFAULT 0,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT chk_users_email CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$')
);

CREATE TABLE profiles (
    user_id      BIGINT       PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    first_name   VARCHAR(100),
    last_name    VARCHAR(100),
    avatar_url   TEXT,
    about        TEXT,
    timezone     VARCHAR(50)  NOT NULL DEFAULT 'Europe/Minsk',
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE goal_categories (
    category_id  SERIAL       PRIMARY KEY,
    name         VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE goals (
    goal_id      BIGSERIAL    PRIMARY KEY,
    user_id      BIGINT       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    category_id  INTEGER      REFERENCES goal_categories(category_id) ON DELETE SET NULL,
    title        VARCHAR(200) NOT NULL,
    description  TEXT,
    deadline     DATE,
    status       goal_status  NOT NULL DEFAULT 'active',
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE roadmaps (
    roadmap_id    BIGSERIAL      PRIMARY KEY,
    goal_id       BIGINT         NOT NULL REFERENCES goals(goal_id) ON DELETE CASCADE,
    ai_model      VARCHAR(100),
    status        roadmap_status NOT NULL DEFAULT 'active',
    generated_at  TIMESTAMPTZ    NOT NULL DEFAULT now(),
    completed_at  TIMESTAMPTZ
);

CREATE TABLE tasks (
    task_id       BIGSERIAL    PRIMARY KEY,
    roadmap_id    BIGINT       NOT NULL REFERENCES roadmaps(roadmap_id) ON DELETE CASCADE,
    position      SMALLINT     NOT NULL CHECK (position > 0),
    title         VARCHAR(200) NOT NULL,
    description   TEXT,
    status        task_status  NOT NULL DEFAULT 'not_done',
    due_date      DATE,
    completed_at  TIMESTAMPTZ,
    CONSTRAINT uq_tasks_position UNIQUE (roadmap_id, position) DEFERRABLE INITIALLY IMMEDIATE
);

CREATE TABLE reports (
    report_id     BIGSERIAL     PRIMARY KEY,
    task_id       BIGINT        NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    content       TEXT          NOT NULL,
    status        report_status NOT NULL DEFAULT 'pending',
    submitted_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE attachments (
    attachment_id  BIGSERIAL       PRIMARY KEY,
    report_id      BIGINT          NOT NULL REFERENCES reports(report_id) ON DELETE CASCADE,
    type           attachment_type NOT NULL,
    url            TEXT            NOT NULL,
    metadata       JSONB           NOT NULL DEFAULT '{}'::jsonb,
    position       SMALLINT        NOT NULL DEFAULT 1,
    uploaded_at    TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE TABLE lobbies (
    lobby_id     BIGSERIAL    PRIMARY KEY,
    owner_id     BIGINT       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    name         VARCHAR(100) NOT NULL,
    mode         lobby_mode   NOT NULL DEFAULT 'solo',
    invite_code  UUID         NOT NULL DEFAULT gen_random_uuid() UNIQUE,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE lobby_members (
    lobby_id   BIGINT      NOT NULL REFERENCES lobbies(lobby_id) ON DELETE CASCADE,
    user_id    BIGINT      NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    goal_id    BIGINT      REFERENCES goals(goal_id) ON DELETE SET NULL,
    joined_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (lobby_id, user_id)
);

CREATE TABLE partnerships (
    partnership_id   BIGSERIAL      PRIMARY KEY,
    lobby_id         BIGINT         NOT NULL,
    user_id          BIGINT         NOT NULL,   -- пользователь, чьи отчёты проверяются
    partner_id       BIGINT         NOT NULL,   -- напарник, проверяющий отчёты
    checkup_period   checkup_period NOT NULL DEFAULT '1_day',
    next_checkup_at  TIMESTAMPTZ    NOT NULL DEFAULT now() + INTERVAL '1 day',
    status           partner_status NOT NULL DEFAULT 'invited',
    created_at       TIMESTAMPTZ    NOT NULL DEFAULT now(),
    CONSTRAINT fk_partnerships_user    FOREIGN KEY (lobby_id, user_id)
        REFERENCES lobby_members(lobby_id, user_id) ON DELETE CASCADE,
    CONSTRAINT fk_partnerships_partner FOREIGN KEY (lobby_id, partner_id)
        REFERENCES lobby_members(lobby_id, user_id) ON DELETE CASCADE,
    CONSTRAINT chk_partnerships_self CHECK (user_id <> partner_id),
    CONSTRAINT uq_partnerships UNIQUE (lobby_id, user_id, partner_id)
);

CREATE TABLE reviews (
    review_id       BIGSERIAL       PRIMARY KEY,
    report_id       BIGINT          NOT NULL UNIQUE REFERENCES reports(report_id) ON DELETE CASCADE,
    partnership_id  BIGINT          NOT NULL REFERENCES partnerships(partnership_id) ON DELETE CASCADE,
    decision        review_decision NOT NULL,
    comment         TEXT,
    reviewed_at     TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE TABLE rating_events (
    rating_event_id  BIGSERIAL     PRIMARY KEY,
    user_id          BIGINT        NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    partnership_id   BIGINT        REFERENCES partnerships(partnership_id) ON DELETE SET NULL,
    delta            INTEGER       NOT NULL CHECK (delta <> 0),
    reason           rating_reason NOT NULL,
    created_at       TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE cups (
    cup_id      BIGSERIAL    PRIMARY KEY,
    roadmap_id  BIGINT       NOT NULL UNIQUE REFERENCES roadmaps(roadmap_id) ON DELETE CASCADE,
    title       VARCHAR(200) NOT NULL,
    awarded_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE event_types (
    event_type_id  SERIAL       PRIMARY KEY,
    code           VARCHAR(50)  NOT NULL UNIQUE,
    description    VARCHAR(255) NOT NULL
);

CREATE TABLE audit_events (
    audit_event_id  BIGSERIAL    PRIMARY KEY,
    event_type_id   INTEGER      NOT NULL REFERENCES event_types(event_type_id),
    user_id         BIGINT       REFERENCES users(user_id) ON DELETE SET NULL,
    entity_name     VARCHAR(50)  NOT NULL,
    entity_id       BIGINT,
    is_success      BOOLEAN      NOT NULL DEFAULT TRUE,
    old_data        JSONB,
    new_data        JSONB,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);
