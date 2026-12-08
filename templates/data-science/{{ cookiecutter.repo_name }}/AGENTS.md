# Repository Instructions

These are repo-local instructions for agents working in this Hoare Lea project. They should be useful even when no personal global agent config or optional skills are installed.

Keep this file focused on how to work in this repo: commands, structure, source-of-truth boundaries, risks, and verification. Put domain vocabulary, invariants, workflows, data semantics, and business rules in `CONTEXT.md`.

## Project overview

Describe the actual Hoare Lea project here. Keep it short and concrete: the client or internal team, what the repo produces, the expected outputs, and what correct work looks like.

## Minimum operating rules

- Make a short plan before non-trivial work: multi-step tasks, debugging, cross-cutting edits, architecture/API changes, data/schema changes, security-sensitive work, or unclear requirements.
- Inspect existing code, tests, configuration, notebooks, and docs before guessing about project behavior.
- Find root causes before patching symptoms unless the task explicitly asks for a temporary workaround.
- Keep changes scoped to the task and avoid unrelated formatting, naming, or architectural churn.
- Do not add production dependencies, change public interfaces, or restructure major folders without a clear project-specific reason.
- Run relevant verification before saying work is complete. If verification is blocked, state exactly what could not be run and why.
- When corrected by the user, update `tasks/lessons.md` if the correction reveals a reusable repo-specific rule.

## Commands

- Treat `README.md` and `Makefile` as the source of truth for setup, test, lint, and run commands.
- Document only non-obvious or project-specific commands here when they exist.
- Prefer `make setup` for initial setup, `make check` for linting and tests, and `uv run --locked ...` for targeted Python commands unless the project documents a different workflow.

## Architecture

- `src/{{ cookiecutter.package_name }}/`: reusable project code; prefer putting durable logic here
- `tests/`: unit tests for code in `src/`
- `notebooks/`: exploration and communication; refactor stable logic back into `src/`
- `conf/`: versioned configuration
- `docs/data.md`: project data setup, transfers and publication commands
- `docs/models.md`: model evaluation, tracking, publication and deployment conventions
- `docs/deployments.md`: opt-in container builds, image publishing and release conventions
- `data/`: local data split into raw, intermediate, model input, and model output stages
- `models/`: trained artifacts or model summaries
- `CONTEXT.md`: domain concepts, invariants, workflows, vocabulary, and data assumptions
- `docs/adr/`: durable architectural, product, modelling, data, and workflow decisions
{% if cookiecutter.include_streamlit_app in ['yes', 'y', 'YES', 'Y'] %}- `app_streamlit/`: Streamlit app scaffold using Hoare Lea branding and styles
- `assets/`: Hoare Lea app assets such as logos and static styling resources
{% endif -%}
{% if cookiecutter.include_fastapi_app in ['yes', 'y', 'YES', 'Y'] %}- `app_fastapi/`: FastAPI app scaffold
{% endif -%}
- `tasks/`: repo-local session scratchpad and lessons

## Task tracking

- Use Shortcut for team planning and delivery status, and GitHub Issues for assignable repository work.
- Follow `.github/ISSUE_TEMPLATE/work.yml` and `.github/labels.json` when creating issues, including through optional skills. Link implementation PRs to their issues using the PR template.
- Use `tasks/todo.md` only as an ephemeral session scratchpad for substantial work in progress.
- Read relevant ADRs in `docs/adr/` before changing architecture, public interfaces, data contracts, modelling assumptions, workflow patterns, or other areas where prior decisions may constrain the change.
- Add durable architectural, product, modelling, data, or workflow decisions as ADRs in `docs/adr/`.
- Use `tasks/lessons.md` for repo-specific corrections, recurring gotchas, or reusable mistakes that should change future work in this repo.

## Conventions

- Keep reusable domain logic out of notebooks and app entry points when practical.
- Prefer extending existing modules under `src/{{ cookiecutter.package_name }}/` before adding parallel helpers.
- Treat raw data as immutable and keep transformations explicit in code.
- Use `conf/storage.yaml` for the project Blob location and follow `docs/data.md` for container setup, transfers and versioned outputs.
- Add or update tests for non-trivial behavior changes.
- Keep documentation up to date when behavior, setup, commands, configuration, data assumptions, or user-facing workflows change.
{% if cookiecutter.include_streamlit_app in ['yes', 'y', 'YES', 'Y'] %}- Keep Hoare Lea Streamlit styling, assets, and visual conventions intact when editing app code.
{% endif -%}
## Risk notes

- Do not commit `.env`, local data, secrets, credentials, or generated model artifacts unless the task explicitly requires it.
- Do not edit generated or derived outputs directly when the source code, config, or pipeline should change instead.
- Keep repo-level instructions specific to this project and avoid duplicating broad personal agent preferences.

## Verification expectations

Before saying done, run the most relevant subset of:

```bash
make check
make build
```

For linting or formatting, use the commands documented in this repo's `Makefile` and `README.md`.
Add extra validation commands here if this project adopts them. Do not claim completion without verification; if something cannot be run, explain exactly what was blocked and what should be run next.
