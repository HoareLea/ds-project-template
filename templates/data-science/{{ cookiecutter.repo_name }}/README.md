# {{ cookiecutter.project_name }}

{{ cookiecutter.description }}

## Getting started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```bash
make setup
make check
```

The project uses Python {{ cookiecutter.minimum_python_version }}, recorded in
`.python-version`, `pyproject.toml` and the Dockerfiles. uv can download the
interpreter when it creates the project environment.

Setup initialises Git, installs the project and its selected extras in `.venv`,
and installs the pre-commit hooks. Commit the generated `uv.lock` with the project
so everyone uses the same dependency versions. After changing dependencies, run
`make sync` to update the environment and lockfile together.

Run `make` for command help. `make test` runs pytest, `make lint` checks code and
formatting, and `make check` runs both. `make build` creates a wheel and source
distribution. `make clean` removes local build and test caches.

Keep shared code in `src/{{ cookiecutter.package_name }}/`. Use notebooks for
exploration and communication, then move reusable logic into the package.

For Blob data, `make data-list`, `make data-pull` and `make data-push` read the
project location from `conf/storage.yaml` and reuse your Azure CLI sign-in.
Members of `HLE.Azure.HLEML-Dev` use the team's existing storage account grant.
See [the data guide](docs/data.md) for first-time setup and transfer examples.

## Team workflow and project locations

Use the [live team documentation](https://tetratechincuk.sharepoint.com/:f:/r/teams/ProductInnovation603/Shared%20Documents/Forms/AllItems.aspx?id=%2Fteams%2FProductInnovation603%2FShared%20Documents%2FGeneral%2FData%20Team%20Projects&p=true&share=cgpO7LL8wZQMR65yFNyqSUBGEgUDATa0agjbdnc%2DWXVHxEZwPg)
for current team processes, briefs and project documents. This README covers
the repository's commands and technical conventions, and [docs/data.md](docs/data.md)
contains project data instructions. In the linked SharePoint area, find or create
the project's folder under **Projects**. Keep its brief and stakeholder deliverables
there and record the folder link, project owner and parent Shortcut story here.

## Issues, branches and pull requests

Use Shortcut for team planning and delivery status. Track assignable repository
work in GitHub Issues using the provided form. Record the outcome or question,
completion criteria and parent Shortcut link where relevant. Assign the issue
when somebody picks it up. An investigation can close with a documented finding.

The team labels are defined in `.github/labels.json`. Create or edit them under
GitHub's Issues → Labels, or install the GitHub CLI, sign in and run the setup
command from your new repository after configuring its GitHub remote:

```bash
gh auth login
uv run --locked python scripts/setup_github_labels.py
```

The command creates or updates the four labels in that file. Use `bug` and
`investigation` where helpful, `blocked` while an action or dependency holds up
work, and `priority: high` for exceptions. Ordinary work needs no priority label.
Use the assignee, open/closed state and linked PR to follow progress. The issue
form records the issue content; labels are selected in GitHub or supplied by the
agent creating the issue.

For analyses and shared experiments, use short branches and reviewed PRs into
`main`. For deployed products, integrate feature PRs into `dev`, then promote
through a release PR into `main`. Create production hotfixes from `main` and
merge the fix back into `dev`.

Link each implementing PR to its GitHub issue and record verification using the
PR template. `Closes #123` closes an issue when the PR merges into the default
branch. A feature PR into `dev` should reference the issue and state whether it
finishes at integration or release. Close it manually at integration when that
is the agreed completion point, or close it through the release PR into `main`.

## Pull request checks

The Project checks workflow runs tests, lint and formatting on PRs to `main` or
`dev`, and on pushes to those branches. Run `make setup` and commit `uv.lock`
before the first push so CI can install the same dependencies as local work.
Tests should use fixtures and synthetic data that can run without cloud credentials.

The PR shows the Tests and lint check. Its Details link opens the workflow run,
where the summary shows passed, failed and skipped counts plus failing test names.
The JUnit report is retained for seven days. A failing test fails the check.
The inactive container workflow template can be enabled when the project has a
deployable service. Follow [the deployment guide](docs/deployments.md) to choose
one or more outputs, publish images to ACR and release them to Container Apps.

## Project structure

```text
{{ cookiecutter.repo_name }}/
├── Makefile                 Project setup and development commands
├── pyproject.toml           Package metadata and dependencies
├── .github/
│   ├── workflows/           Active project checks
│   └── workflow-templates/  Opt-in container builds
├── conf/
│   └── storage.yaml         Project Blob location
├── data/
│   ├── 01_raw/              Local copies of original deliveries
│   ├── 02_intermediate/     Disposable transformations
│   ├── 03_model_input/      Prepared model inputs
│   └── 04_model_output/     Results and predictions
├── docs/
{% if cookiecutter.include_agent_scaffolding == 'yes' -%}
│   ├── adr/                 Decision records
{% endif -%}
│   ├── data.md              Data setup and transfers
│   ├── models.md            Training, tracking and model publication
│   ├── deployments.md       Container builds and releases
│   └── authentication.md   Employee sign-in and API access
{% if cookiecutter.include_fastapi_app == 'yes' -%}
├── app_fastapi/             API and Dockerfile
{% endif -%}
{% if cookiecutter.include_streamlit_app == 'yes' -%}
├── app_streamlit/           Streamlit app and Dockerfile
├── assets/                  App branding and images
├── .streamlit/              Streamlit configuration
{% endif -%}
{% if cookiecutter.include_reference_examples == 'yes' -%}
├── examples/                Worked reference examples
{% endif -%}
{% if cookiecutter.include_agent_scaffolding == 'yes' -%}
├── AGENTS.md                Repository instructions
├── CONTEXT.md               Domain vocabulary and assumptions
├── tasks/                   Session notes and lessons
{% endif -%}
├── models/                  Local model artefacts
├── notebooks/               Exploratory notebooks
├── references/              Data dictionaries and supporting material
├── scripts/                 Blob transfers and GitHub label setup
├── src/{{ cookiecutter.package_name }}/    Reusable Python code
└── tests/                   Package tests
```

## Project data

The project Blob location is recorded in `conf/storage.yaml`. Agree a central
location for project-owned files before sharing datasets. Follow
[the project data guide](docs/data.md) to create a private container in
`ttdvukwdevsthlemlshared`, sign in, fetch inputs and publish outputs. The routine
workflow uses one copy command in each direction. Keep credentials and SAS tokens out of
version-controlled configuration. Authenticate using your work identity when
accessing storage from the VM.

Treat original deliveries as immutable. Work from local copies under `data/` and
publish shared results under a new version. Local data, models and `.env` are
ignored by Git. Keep source versions, units, timezones and transformation commands
with the analysis so another analyst can reproduce it.

{% if cookiecutter.include_reference_examples == 'yes' %}
## Reference examples

See [examples/README.md](examples/README.md) for Blob transfers, a Fabric Gold query,
local model training, shared MLflow tracking and PostHog for Streamlit and APIs.
Run examples from this repository's root. Each example's optional dependencies
are installed when that example is used.
{% endif %}

{% if cookiecutter.include_reference_examples == 'yes' or cookiecutter.include_streamlit_app == 'yes' or cookiecutter.include_fastapi_app == 'yes' %}
## Product analytics

Add PostHog when an app needs usage tracking. Use the team's shared EU PostHog
project and the existing event/property vocabulary so usage aligns across apps.
Configure the shared project token and ingestion host for each deployment.
{% if cookiecutter.include_reference_examples == 'yes' %}
The [PostHog examples](examples/posthog/README.md) include a shared helper, Streamlit
session handling and FastAPI lifecycle setup. Tracking is disabled until configured.
{% else %}
The template's optional reference examples contain Streamlit and FastAPI
walkthroughs to adopt when needed.
{% endif %}
{% endif %}

## Models and experiment tracking

Start with local training and a versioned model bundle. Add MLflow when experiments
need shared tracking, while keeping training on the VM. Follow
[the model guide](docs/models.md) for evaluation, publication and deployment.
Add the relevant dependencies and Azure components when the project adopts those
workflows.

## Local configuration

Use `.env` for local settings or secrets and keep real credentials out of commits.
Add source-specific connections only when the project needs them.

## Notebooks and code quality

Pre-commit runs Ruff and strips notebook outputs using the versions installed
from `uv.lock`. It also checks that the lockfile matches `pyproject.toml`.
Use `make format` to apply lint fixes and formatting, and `make hooks` to run all
hooks on tracked files. Hooks may update files, so review and stage those changes
before retrying the commit. The existing `make ruff` command is an alias for
`make format`.

For notebook work, run `uv add --dev ipykernel` once and select this project's
`.venv/bin/python` as the notebook kernel in your VM editor. Commit the updated
project file and lockfile so teammates get the same kernel dependencies.

The starter notebook uses the project package and configuration. Add analysis
libraries as needed, for example with `uv add pandas`.

For automatic reloads in a notebook:

```python
%load_ext autoreload
%autoreload 2
```
{% if cookiecutter.include_streamlit_app == 'yes' %}
## Streamlit

```bash
make streamlit-dev
```

After `make setup`, this serves the app at `http://127.0.0.1:8501`. Stop it with Ctrl+C.
The app uses Hoare Lea styling and assets. Use
`make streamlit-build` and `make streamlit-run` to try its container. Stop it with
`make streamlit-stop` or Ctrl+C. `make kill-streamlit` is an alias for the stop command.
{% endif %}
{% if cookiecutter.include_fastapi_app == 'yes' %}
## FastAPI

```bash
make fastapi-dev
```

After `make setup`, this serves the API at `http://127.0.0.1:8000` and reloads
when Python files change. Stop it with Ctrl+C. Use `make fastapi-build` and `make fastapi-run` to try its
container on port 8000. Stop it with `make fastapi-stop` or Ctrl+C.
`make kill-fastapi` is an alias for the stop command.
{% endif %}
{% if cookiecutter.include_fastapi_app == 'yes' or cookiecutter.include_streamlit_app == 'yes' %}
Container builds use the committed lockfile. `.dockerignore` excludes local
secrets, data, models and development caches from the build context. If a release
bundles a model or other artefact, declare that specific build input explicitly.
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
