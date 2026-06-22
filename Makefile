.PHONY: dev migrate seed test publish

dev:
	docker-compose up

migrate:
	docker-compose exec backend alembic upgrade head

seed:
	docker-compose exec backend python -m app.seed

test:
	docker-compose exec backend pytest
	docker-compose exec frontend npm test

publish:
	# Bump version and publish SDKs
	# This is a placeholder; implement as needed
	echo "Publish SDKs"