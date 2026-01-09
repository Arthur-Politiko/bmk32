up:
	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml up -d

down:
	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml down

logs:
	docker compose -f ./docker-compose.yml -f ./wekan/docker-compose.yml logs -f