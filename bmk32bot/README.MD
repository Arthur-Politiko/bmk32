# Telegram бот "скелет"

Этот проект представляет собой базовый скелет Telegram-бота, созданного с использованием библиотеки aiogram.

## Функциональность

1. Бот работает в тестовой группе (добавляется вручную)
2. Видит сообщения
3. На команду /ping отвечает "pong"
4. Логирует chat_id, user_id, message_id, text

## База данных

Основные таблицы:
- `messages` - журнал входящих сообщений
- `wekan_cards_state` - состояние карточек Wekan для синхронизации и уведомлений
- `tasks_state` - универсальный слепок задач из разных источников (Wekan/Jira/…)
- `sync_cursors` - курсоры инкрементальной синхронизации

## Установка зависимостей

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Переменные окружения

Создайте файл `.env` в каталоге `bmk32bot/` или установите переменные окружения вручную. Рекомендуется использовать `.env.example` как шаблон.

Пример `.env.example`:

```text
BOT_TOKEN=
DB_HOST=database
DB_NAME=telegram_bot
DB_USER=bot_user
DB_PASSWORD=bot_password
```

Заполните `.env` значениями (НЕ коммитите реальные секреты).

> Если у вас есть `credentials/bot-key.json`, перенесите только значение токена в `.env` и удалите `credentials/` из репозитория.

## Запуск бота локально

Активируйте виртуальное окружение и установите зависимости, затем запустите скрипт:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

`requirements.txt` уже содержит `python-dotenv`, поэтому `main.py` автоматически подхватит `.env` при использовании `python-dotenv`.

## Запуск в Docker

Если вы используете `docker-compose` (корневой `docker-compose.yml`), запустите:

```bash
docker compose up --build
```

## Остановка сервисов

```bash
docker compose down
```
