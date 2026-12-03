# Makefile for {{cookiecutter.project_name}}

SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help setup sync test lint format ruff check hooks build clean

help:
	@printf '%s\n' \
		"setup   Initialise Git, install dependencies and enable pre-commit" \
		"sync    Install dependencies from the project configuration" \
		"test    Run the test suite" \
		"lint    Check Python and notebook linting and formatting" \
		"format  Apply Ruff fixes and formatting" \
		"check   Run linting and tests" \
		"hooks   Run all pre-commit hooks on tracked files" \
		"build   Build the Python wheel and source distribution" \
		"clean   Remove local build and test caches"
{% if cookiecutter.include_streamlit_app == 'yes' %}
	@printf '%s\n' \
		"streamlit-build / streamlit-run / streamlit-stop   Manage this project's Streamlit container"
{% endif %}
{% if cookiecutter.include_fastapi_app == 'yes' %}
	@printf '%s\n' \
		"fastapi-build / fastapi-run / fastapi-stop   Manage this project's API container"
{% endif %}

setup: sync
	@if [ ! -e .git ]; then git init -b main; fi
	uv run --locked pre-commit install

sync:
	uv sync --all-extras

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .

format:
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

ruff: format

check: lint test

hooks:
	uv run --locked pre-commit run --all-files

build:
	uv build

clean:
	rm -rf .pytest_cache .ruff_cache test-results build dist

{% if cookiecutter.include_streamlit_app|lower in ['yes', 'y'] -%}

.PHONY: streamlit-build streamlit-run streamlit-stop kill-streamlit
streamlit-build:
	docker build -f app_streamlit/Dockerfile -t {{cookiecutter.repo_name}}_webapp .

streamlit-run:
	docker run --rm --name {{cookiecutter.repo_name}}_webapp -p 8501:8501 {{cookiecutter.repo_name}}_webapp

streamlit-stop:
	docker stop {{cookiecutter.repo_name}}_webapp

kill-streamlit: streamlit-stop

{% endif -%}
{% if cookiecutter.include_fastapi_app|lower in ['yes', 'y'] -%}

.PHONY: fastapi-build fastapi-run fastapi-stop kill-fastapi
fastapi-build:
	docker build -f app_fastapi/Dockerfile -t {{cookiecutter.repo_name}}_api .

fastapi-run:
	docker run --rm --name {{cookiecutter.repo_name}}_api -p 8000:8000 {{cookiecutter.repo_name}}_api

fastapi-stop:
	docker stop {{cookiecutter.repo_name}}_api

kill-fastapi: fastapi-stop

{% endif -%}
