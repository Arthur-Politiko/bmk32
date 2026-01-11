# BMK32 - Telegram Bot with Wekan Integration

This project is a Telegram bot that integrates with Wekan (open-source Kanban board) and PostgreSQL database, all deployed in Docker containers. The bot allows users to create tasks via Telegram, synchronize them with Wekan, and receive summaries of current tasks.

## Key Features

### Telegram Bot
- Create tasks using the `/task <text> [@assignee] [deadline]` command
- Save user emails using the `/email user@example.com` command
- Get task summaries using the `/brief` command
- View task lists using the `/get_task` command
- Check bot status using the `/status` command
- Log all messages to the database
- Administrative commands (`/reset_db`, `/announce`)

### Wekan Integration
- Synchronization of cards from Wekan to the local database
- Tracking changes in cards
- Notifications about upcoming deadlines
- Mapping Telegram users to Wekan users by email

### PostgreSQL Database
Tables:
- `actions` - information about user actions
- `messages` - Telegram message logs
- `bindings` - links between actions and Wekan cards
- `wekan_cards_state` - state of Wekan cards
- `user_identities` - user mapping table (Telegram ID, username, email)
- `tasks_state` - canonical snapshot of tasks from different sources
- `sync_cursors` - synchronization cursors for incremental sources

## Project Structure

- `bmk32bot/` - Telegram bot directory
- `database/` - PostgreSQL configuration directory
- `docker-compose.yml` - File for running all services
- `wekan/` - Wekan configuration directory

## Requirements

- Docker and docker-compose
- Telegram bot token

## Quick Start

1. Export the bot token to an environment variable:
   ```bash
   export BOT_TOKEN=your_bot_token
   ```

2. Start the services:
   ```bash
   docker-compose up --build
   ```

## Bot Commands

- `/ping` - Check bot operation
- `/task <text> [@assignee] [deadline]` - Create a task
- `/get_task` - Get task list
- `/brief` - Get task summary
- `/email user@example.com` - Save user email
- `/status` - Check application status
- `/reset_db` - Reset database status
- `/announce <text>` - (Admins only) Announce to group

## Configuration

Main configuration parameters are set via environment variables in the `.env` file:
- `BOT_TOKEN` - Telegram bot token
- `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` - Database connection parameters
- `WEKAN_BASE_URL`, `WEKAN_USERNAME`, `WEKAN_PASSWORD` - Wekan connection parameters
- `TG_GROUP_CHAT_ID` - Telegram group ID for sending notifications
- `ADMIN_USER_IDS` - List of bot administrator IDs (comma separated)

## Stopping Services

```bash
docker compose down
