FROM postgres:13

ENV POSTGRES_DB=telegram_bot
ENV POSTGRES_USER=bot_user
ENV POSTGRES_PASSWORD=bot_password

COPY init.sql /docker-entrypoint-initdb.d/

EXPOSE 5432