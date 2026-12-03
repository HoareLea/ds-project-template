# {{ cookiecutter.project_name }}

{{ cookiecutter.description }}

## Getting started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```bash
make setup
make test
```

The project uses Python {{ cookiecutter.minimum_python_version }}, recorded in
`.python-version`, `pyproject.toml` and the Dockerfiles. uv can download the
interpreter when it creates the project environment.

Setup initialises Git, installs the project and its selected extras in `.venv`,
and installs the pre-commit hooks. Tests can also be run with `uv run pytest`.
Run `uv build` to check that the Python package builds.

Keep shared code in `src/{{ cookiecutter.package_name }}/`. Use notebooks for
exploration and communication, then move reusable logic into the package.

## Project structure

- `src/{{ cookiecutter.package_name }}/` contains reusable Python code.
- `tests/` contains tests for the package.
- `notebooks/` contains exploratory notebooks.
- `conf/` contains version-controlled configuration, including `storage.yaml`.
- `data/01_raw/` contains local copies of original deliveries.
- `data/02_intermediate/` contains disposable transformation results.
- `data/03_model_input/` contains prepared model inputs.
- `data/04_model_output/` contains local model results.
- `models/` contains local model artefacts.
- `references/` contains data dictionaries and explanatory material.
{% if cookiecutter.include_streamlit_app == 'yes' %}
- `app_streamlit/` contains the Streamlit starter.
- `assets/` and `.streamlit/` contain Hoare Lea app assets and configuration.
{% endif %}
{% if cookiecutter.include_fastapi_app == 'yes' %}
- `app_fastapi/` contains the FastAPI starter.
{% endif %}
{% if cookiecutter.include_agent_scaffolding == 'yes' %}
- `AGENTS.md` records repository-specific operating instructions.
- `CONTEXT.md` records domain concepts and data assumptions.
- `docs/adr/` contains durable decision records.
- `tasks/` contains optional session notes and reusable project lessons.
{% endif %}

## Project data

The project Blob location is recorded in `conf/storage.yaml`. Agree a central
location for project-owned files before sharing datasets.
Keep credentials and SAS tokens out of
version-controlled configuration. Authenticate using your work identity when
accessing storage from the VM.

Treat original deliveries as immutable. Work from local copies under `data/` and
publish shared results under a new version. Local data, models and `.env` are
ignored by Git. Keep source versions, units, timezones and transformation commands
with the analysis so another analyst can reproduce it.

## Local configuration

Use `.env` for local settings or secrets and keep real credentials out of commits.
Add source-specific connections only when the project needs them.

## Notebooks and code quality

Pre-commit runs Ruff and strips notebook outputs. Run `uv run ruff check src tests`
for linting and `uv run ruff format --check src tests` to check formatting.
Use `make ruff` to format Python files.

For automatic reloads in a notebook:

```python
%load_ext autoreload
%autoreload 2
```
{% if cookiecutter.include_streamlit_app == 'yes' %}
## Streamlit

```bash
uv run --extra streamlit streamlit run app_streamlit/app.py
```

The app uses Hoare Lea styling and assets. A Dockerfile is available under
`app_streamlit/` for later container deployment.
{% endif %}
{% if cookiecutter.include_fastapi_app == 'yes' %}
## FastAPI

```bash
uv run --extra api uvicorn app_fastapi.main:app --reload
```

A Dockerfile is available under `app_fastapi/` for later container deployment.
{% endif %}
{% if cookiecutter.include_agent_scaffolding == 'yes' %}
## Working with agents

Read AGENTS.md before making changes and fill in project-specific commands and
constraints as they become clear. Use CONTEXT.md for domain vocabulary, units,
data assumptions and business rules. Read relevant ADRs before revisiting a
recorded decision.

The optional `grill-me` skill helps clarify an idea or requirement. For ordinary
issue creation, ask the agent directly and follow the repository's issue template
and existing labels. External skill packs can be configured when useful.
{% endif %}
