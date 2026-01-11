-- Создание таблицы actions
CREATE TABLE actions (
    id SERIAL PRIMARY KEY,
    chat_id BIGINT NOT NULL,
    message_id BIGINT NOT NULL,
    type VARCHAR(50) NOT NULL,
    payload_json JSONB NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'awaiting_confirmation',
    wekan_card_id VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы messages
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    telegram_message_id BIGINT NOT NULL,
    chat_id BIGINT NOT NULL,
    text TEXT NOT NULL,
    user_id BIGINT NOT NULL,
    ts TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы bindings
CREATE TABLE bindings (
    id SERIAL PRIMARY KEY,
    action_id INTEGER REFERENCES actions(id),
    wekan_card_id VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы wekan_cards_state
CREATE TABLE wekan_cards_state (
    wekan_card_id VARCHAR(255) PRIMARY KEY,
    board_id VARCHAR(255) NOT NULL,
    board_title TEXT NULL,
    list_id VARCHAR(255) NOT NULL,
    list_title TEXT NULL,
    title TEXT NOT NULL,
    due_at TIMESTAMP NULL,
    assignee_ids TEXT NULL, -- JSON array of assignee IDs
    updated_at TIMESTAMP NOT NULL,
    first_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notified_assignee BOOLEAN NOT NULL DEFAULT FALSE,
    notified_due_24h BOOLEAN NOT NULL DEFAULT FALSE,
    notified_overdue DATE NULL
);

-- Индексы для улучшения производительности
CREATE INDEX idx_actions_chat_id ON actions(chat_id);
CREATE INDEX idx_actions_message_id ON actions(message_id);
CREATE INDEX idx_actions_status ON actions(status);
CREATE INDEX idx_messages_chat_id ON messages(chat_id);
CREATE INDEX idx_messages_telegram_message_id ON messages(telegram_message_id);
CREATE INDEX idx_bindings_action_id ON bindings(action_id);
CREATE INDEX idx_bindings_wekan_card_id ON bindings(wekan_card_id);
CREATE INDEX IF NOT EXISTS idx_cards_due_at ON wekan_cards_state(due_at);
CREATE INDEX IF NOT EXISTS idx_wekan_cards_state_last_seen_at ON wekan_cards_state(last_seen_at);
CREATE INDEX IF NOT EXISTS idx_cards_notified_assignee ON wekan_cards_state(notified_assignee);
CREATE INDEX IF NOT EXISTS idx_wekan_cards_state_assignee_ids ON wekan_cards_state(assignee_ids);
CREATE INDEX IF NOT EXISTS idx_cards_notified_due_24h ON wekan_cards_state(notified_due_24h);
CREATE INDEX IF NOT EXISTS idx_cards_list_title ON wekan_cards_state(list_title);
CREATE INDEX IF NOT EXISTS idx_wekan_cards_state_notified_overdue ON wekan_cards_state(notified_overdue);

-- Rename legacy user_emails if present
ALTER TABLE IF EXISTS user_emails RENAME TO user_identities;

-- Canonical user identity mapping (sink <-> source)
CREATE TABLE IF NOT EXISTS user_identities (
    id SERIAL PRIMARY KEY,
    sink TEXT NOT NULL DEFAULT 'telegram',
    sink_user_id BIGINT NOT NULL,
    sink_username VARCHAR(255),
    email VARCHAR(255),
    source TEXT NULL,
    source_user_id TEXT NULL,
    source_username TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS sink TEXT DEFAULT 'telegram';
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS sink_user_id BIGINT;
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS sink_username VARCHAR(255);
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS email VARCHAR(255);
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS source_user_id TEXT;
ALTER TABLE user_identities
    ADD COLUMN IF NOT EXISTS source_username TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS idx_user_identities_sink_user
    ON user_identities(sink, sink_user_id);
CREATE INDEX IF NOT EXISTS idx_user_identities_email
    ON user_identities(email);
CREATE INDEX IF NOT EXISTS idx_user_identities_source_user
    ON user_identities(source, source_user_id);

-- Canonical tasks snapshot table
CREATE TABLE IF NOT EXISTS tasks_state (
    source TEXT NOT NULL,
    source_task_id TEXT NOT NULL,
    source_updated_at TIMESTAMPTZ NOT NULL,
    project_id TEXT NULL,
    project_name TEXT NULL,
    container_id TEXT NULL,
    container_name TEXT NULL,
    status_category TEXT NOT NULL DEFAULT 'unknown',
    title TEXT NOT NULL,
    description TEXT NULL,
    url TEXT NULL,
    assignee_ids JSONB NULL,
    assignee_names JSONB NULL,
    due_at TIMESTAMPTZ NULL,
    labels JSONB NULL,
    priority TEXT NULL,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notified_assignee BOOLEAN NOT NULL DEFAULT FALSE,
    notified_due_24h BOOLEAN NOT NULL DEFAULT FALSE,
    notified_overdue DATE NULL,
    extra JSONB NULL,
    PRIMARY KEY (source, source_task_id)
);

ALTER TABLE tasks_state
    ADD CONSTRAINT tasks_state_status_category_chk
    CHECK (status_category IN ('todo', 'doing', 'done', 'blocked', 'unknown'));

CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks_state(due_at);
CREATE INDEX IF NOT EXISTS idx_tasks_status_category ON tasks_state(status_category);
CREATE INDEX IF NOT EXISTS idx_tasks_notified_assignee ON tasks_state(notified_assignee);
CREATE INDEX IF NOT EXISTS idx_tasks_notified_due_24h ON tasks_state(notified_due_24h);
CREATE INDEX IF NOT EXISTS idx_tasks_notified_overdue ON tasks_state(notified_overdue);
CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks_state(source, project_id);
CREATE INDEX IF NOT EXISTS idx_tasks_container ON tasks_state(source, container_id);
CREATE INDEX IF NOT EXISTS gin_tasks_assignee_ids ON tasks_state USING GIN (assignee_ids);

-- Universal sync cursors table
CREATE TABLE IF NOT EXISTS sync_cursors (
    source TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    cursor_type TEXT NOT NULL,
    cursor_value TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (source, scope_key)
);

-- Backfill canonical tasks_state from existing Wekan snapshot
INSERT INTO tasks_state (
    source,
    source_task_id,
    source_updated_at,
    project_id,
    project_name,
    container_id,
    container_name,
    status_category,
    title,
    due_at,
    assignee_ids,
    first_seen_at,
    last_seen_at,
    notified_assignee,
    notified_due_24h,
    notified_overdue,
    extra
)
SELECT
    'wekan' AS source,
    wekan_card_id AS source_task_id,
    updated_at::timestamptz AS source_updated_at,
    board_id AS project_id,
    board_title AS project_name,
    list_id AS container_id,
    list_title AS container_name,
    CASE
        WHEN list_title = 'Done' THEN 'done'
        ELSE 'unknown'
    END AS status_category,
    title,
    due_at::timestamptz,
    CASE
        WHEN assignee_ids IS NULL OR assignee_ids = '' THEN '[]'::jsonb
        ELSE assignee_ids::jsonb
    END AS assignee_ids,
    first_seen_at::timestamptz,
    last_seen_at::timestamptz,
    notified_assignee,
    notified_due_24h,
    notified_overdue,
    NULL::jsonb AS extra
FROM wekan_cards_state
ON CONFLICT (source, source_task_id) DO UPDATE
SET
    source_updated_at = EXCLUDED.source_updated_at,
    project_id = EXCLUDED.project_id,
    project_name = EXCLUDED.project_name,
    container_id = EXCLUDED.container_id,
    container_name = EXCLUDED.container_name,
    status_category = EXCLUDED.status_category,
    title = EXCLUDED.title,
    due_at = EXCLUDED.due_at,
    assignee_ids = EXCLUDED.assignee_ids,
    last_seen_at = EXCLUDED.last_seen_at;
