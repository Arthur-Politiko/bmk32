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

-- Индексы для улучшения производительности
CREATE INDEX idx_actions_chat_id ON actions(chat_id);
CREATE INDEX idx_actions_message_id ON actions(message_id);
CREATE INDEX idx_actions_status ON actions(status);
CREATE INDEX idx_messages_chat_id ON messages(chat_id);
CREATE INDEX idx_messages_telegram_message_id ON messages(telegram_message_id);
CREATE INDEX idx_bindings_action_id ON bindings(action_id);
CREATE INDEX idx_bindings_wekan_card_id ON bindings(wekan_card_id);