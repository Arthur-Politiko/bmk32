up:
# 	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml up -d
	docker compose -f ./docker-compose.yml up -d

down:
# 	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml down
	docker compose -f ./docker-compose.yml down

logs:
# 	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml logs -f
	docker compose -f ./docker-compose.yml logs -f

build:
# 	docker compose down && docker compose -f ./docker-compose.yml up -d --build && docker compose -f ./wekan/docker-compose.yml up -d && sleep 5 && docker logs telegram_bot --tail 20
	docker compose down && docker compose up -d --build && sleep 5 && docker logs telegram_bot --tail 20

test-sync:
	docker exec telegram_bot python test_wekan_sync.py