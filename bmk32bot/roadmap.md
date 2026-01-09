## Recommended project structure and roadmap

Ниже — рекомендованная структура проекта и короткая дорожная карта для развития бота.

Пример структуры:

```
bmk32bot/
  main.py            # точка входа (раньше app.py)
  config.py          # конфигурация (чтение из env)
  db.py              # подключение и helpers для БД
  models.py          # ORM/структуры данных
  wekan_client.py    # интеграция с Wekan
  handlers/
    commands.py      # обработчики команд
    callbacks.py     # callback/query handlers
  services/
    task_service.py  # бизнес-логика задач
    dedup.py         # логика дедупликации/фильтров
  migrations/        # миграции (alembic)
  tests/             # unit/integration tests
  .env.example       # пример переменных окружения
  requirements.txt
  Dockerfile
  docker-compose.yml
  README.MD
  LICENSE
  .gitignore
```

Короткие пояснения:

- `config.py` — читает переменные окружения и предоставляет централизованный доступ к конфигурации.
- `db.py` — создаёт пул подключений и содержит функции-утилиты для работы с БД.
- `services/` — содержит бизнес-логику, независимую от фреймворка бота.
- `migrations/` — хранит миграции (если используете Alembic или другую систему миграций).

Environment и безопасность

- Добавьте файл `.env.example` с перечнем необходимых переменных (без значений): `BOT_TOKEN`, `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
- Никогда не коммитьте реальные секреты — `.env` и `credentials/` должны быть в `.gitignore`.

Milestones (пример):

- v0.1 — минимально рабочий бот: обработка `/ping`, `/task`, логирование сообщений в PostgreSQL.
- v0.2 — бизнес-логика задач в `services.task_service`, простые тесты, Docker + docker-compose.
- v0.3 — интеграция с Wekan (`wekan_client.py`), вебхуки/обратная синхронизация.
- v1.0 — CI, миграции в production-ready виде, релиз.

Tests & CI

- Добавьте `tests/` с unit-тестами для `services/` и моками для БД.
- Пример CI: `.github/workflows/ci.yml` — запуск линтера (flake8/ruff), тестов и проверка сборки Docker-образа.

Run & dev flow (коротко)

1. Скопировать `.env.example` в `.env` и заполнить значения.
2. Запустить в окружении разработчика:
```bash
cp .env.example .env
# заполните .env
docker compose up --build
```

Дополнительно: если используете локальный Python venv для разработки, описать команды запуска и тестов в `README.MD`.

Security note: если секреты уже попали в git, удалите их из истории (например, используя `git filter-repo` или `bfg`) и замените токены/пароли.

## recomended project structure

```
bmk32bot/
  app.py
  config.py
  db.py
  models.py
  wekan_client.py
  handlers/
    commands.py
    callbacks.py
  services/
    task_service.py
    dedup.py
  migrations/   (если alembic)
  .env
  ```