# Makefile for {{cookiecutter.project_name}}

SHELL := /bin/bash

.PHONY: setup
setup:
	# Initialise git
	git init

	# Create a virtual environment and install dependencies (dev installed by default)
	uv sync --all-extras

	# Install pre-commit hooks
	source .venv/bin/activate && pre-commit install

{% if cookiecutter.include_streamlit_app|lower in ['yes', 'y'] -%}

.PHONY: streamlit-build
streamlit-build:
	docker build -f app_streamlit/Dockerfile -t {{cookiecutter.repo_name}}_webapp .

.PHONY: streamlit-run
streamlit-run:
	docker run -p 8501:8501 {{cookiecutter.repo_name}}_webapp

.PHONY: kill-streamlit
kill-streamlit:
	kill -9 $(lsof -t -i:8501)

{% endif -%}
{% if cookiecutter.include_fastapi_app|lower in ['yes', 'y'] -%}

.PHONY: fastapi-build
fastapi-build:
	docker build -f app_fastapi/Dockerfile -t {{cookiecutter.repo_name}}_api .

.PHONY: fastapi-run
fastapi-run:
	docker run -p 8000:8000 {{cookiecutter.repo_name}}_api

.PHONY: kill-fastapi
kill-fastapi:
	kill -9 $(lsof -t -i:8000)

{% endif -%}

.PHONY: clean
clean:
	docker system prune

.PHONY: test
test:
	uv run pytest

.PHONY: ruff
ruff:
	# Run ruff
	uv run ruff format
