.PHONY: dev install lint test check docker-build terraform-check

install:
	python3 -m pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload --port 8080

lint:
	ruff check .
	ruff format --check .

test:
	pytest

check: lint test

docker-build:
	docker build -t do-inference-ticket-triage .

terraform-check:
	terraform -chdir=terraform fmt -check
	terraform -chdir=terraform validate
