# Hoare Lea Data Science Project Template

Start a project with either a Python data science structure or a minimal,
language-agnostic agent setup. A project can grow in the same repository as its
requirements become clearer.

## Generate a project

Install Cookiecutter 2.6 or later in the 2.x series, then choose a starter:

```bash
pip install 'cookiecutter>=2.6,<3'
cookiecutter gh:HoareLea/ds-project-template
```

The first prompt selects a starter. Each starter then asks only its own questions.
Generation creates files locally. Record the project's setup and run commands as
work develops.

| Starter | Contents | Typical use |
| --- | --- | --- |
| Data science | Python package, uv, pytest, notebooks, ignored local data folders and optional apps and agent scaffolding | Analyses, modelling and projects that may grow into deployed tools |
| Agent-only | README, AGENTS.md, CONTEXT.md and tasks/lessons.md, with no language-specific tooling | Lightweight PoCs where the language and tools are still open |

Preview the [DS project structure](<templates/data-science/{{ cookiecutter.repo_name }}/README.md#project-structure>).
Each generated README shows the folders for the options you selected.

Choose a starter directly when scripting or working from a local checkout:

```bash
cookiecutter gh:HoareLea/ds-project-template --directory templates/data-science
cookiecutter gh:HoareLea/ds-project-template --directory templates/agent-only

# Example from this repository, accepting DS defaults.
cookiecutter . --no-input project_name='Example Analysis'
```

With `--no-input` at the repository root, the data science starter is selected.
An agent-only experiment can adopt the DS structure or individual app scaffolds
later while keeping its existing repository and history.

## Choose the parts the project needs

| Work | Starting point and additions |
| --- | --- |
| Proof of concept (PoC), including a quick AI-assisted experiment | Timebox one question. Use agent-only if the tools are open, or DS if the test needs notebooks, data transfers or modelling. Record the finding and next decision. |
| One-off analysis | DS defaults; use notebooks or scripts, record input versions and publish the agreed result |
| App or API | DS with the relevant app scaffold; enable container builds when there is an output to release |
| ML model | DS with local training and a versioned model bundle; add shared MLflow tracking when comparing experiments across the team |

POC, MVP and product are stages of the same project. Keep the repository and add
the tests, app components, tracking and release steps the work needs as it grows.
The app options, reference examples and agent scaffolding are independent choices.

To adopt scaffolding later, generate a temporary project with the desired options
and copy the relevant pieces into the existing repository through a reviewed PR.

## Prompts

Both starters ask for `project_name`, `repo_name` and `description`. The DS starter
also asks for the following:

| Prompt | Default | Purpose |
| --- | --- | --- |
| `package_name` | Repo name with hyphens replaced by underscores | ASCII Python identifier used for imports and packaging. Start with a letter and end with a letter or digit. |
| `minimum_python_version` | 3.14 | Python version used locally and in container images, and the package's minimum supported version |
| `author_name` | Author Name | Package metadata |
| `include_agent_scaffolding` | yes | AGENTS.md, CONTEXT.md, ADR template and optional session notes |
| `include_streamlit_app` | no | Streamlit app with Hoare Lea branding |
| `include_fastapi_app` | no | FastAPI app |
| `include_reference_examples` | no | Worked Blob, Fabric, local model, MLflow and PostHog examples with optional dependencies installed when used |
| `blob_project_url` | Empty | HTTPS location for project-owned files, recorded in conf/storage.yaml |

For Blob storage, create one private container per project in the existing team
account, then use its URL, for example
`https://ttdvukwdevsthlemlshared.blob.core.windows.net/my-project`.
The URL identifies a location and must exclude SAS tokens or credentials. It can
remain empty until the project has an agreed storage location. Generation records
the URL locally. The project owner arranges storage access separately.

Generated data commands use Microsoft Entra authentication with your Azure CLI
sign-in. IT has granted the team's `HLE.Azure.HLEML-Dev` group access on
the storage account, which covers new project containers. The commands require
a Blob data role.

The Streamlit and FastAPI options are independent. The generated README describes
only the selected apps. The previous `database_type` and `azure_ml_project` options
have been retired. Existing generated projects retain their own code and settings.

## Working with agents

Keep AGENTS.md focused on repository commands, constraints and verification.
Use CONTEXT.md for domain language and assumptions, and tasks/lessons.md for reusable
project lessons. The DS starter also includes ADRs for durable decisions and an
optional session scratchpad for active work.

The optional `grill-me` skill helps clarify goals and tradeoffs. For ordinary issue
creation, ask the agent directly and point it at the repository's issue template
and existing labels. `to-issues` can help split larger plans when configured to use
the team's issue conventions.

## Team documentation and technical guides

The [live team documentation](https://tetratechincuk.sharepoint.com/:f:/r/teams/ProductInnovation603/Shared%20Documents/Forms/AllItems.aspx?id=%2Fteams%2FProductInnovation603%2FShared%20Documents%2FGeneral%2FData%20Team%20Projects&p=true&share=cgpO7LL8wZQMR65yFNyqSUBGEgUDATa0agjbdnc%2DWXVHxEZwPg)
is maintained in SharePoint. Use it for the current team processes, briefs and
project documents.

Each generated DS project includes its own README and
[data guide](<templates/data-science/{{ cookiecutter.repo_name }}/docs/data.md>)
with repository commands, new-project Blob setup, and routine data transfers.
These project instructions are included when agent scaffolding and reference
examples are switched off.

Generated DS projects also include a [deployment guide](<templates/data-science/{{ cookiecutter.repo_name }}/docs/deployments.md>)
and an inactive container workflow under `.github/workflow-templates/`. Enable it
when the project has a deployable output. A matrix supports APIs, Streamlit apps
and other containers in the same repository. It validates PR builds, publishes
images from `main` to the team's ACR, and records image digests for a separate release.

Choose `include_reference_examples=yes` to copy `examples/` into a DS project.
The Blob example includes synthetic UTC/kWh data and a local transformation.
The Fabric example queries the team's Gold SQL endpoint with Azure CLI credentials.
The local model example trains and saves a pipeline without Azure. The MLflow
example uses the same trainer and logs results to the existing team workspace.
The PostHog examples reuse the helper and event schema from Fabric Utility
Uploader, Peak Analysis Tool and Cascade API. Configure the shared EU project
token and ingestion host to enable tracking for a deployment.
Examples can also be adopted from the template later. Install each example's
optional dependencies when trying or adopting it.

## Check the template

From this repository, run the generation checks in the environment where
Cookiecutter is installed (also install `tomli` if running checks on Python
below 3.11):

```bash
python -m unittest discover -s tests -v
```

These checks generate real projects in temporary directories and cover both
starters, optional app combinations, agent scaffolding and Blob URL validation.
Follow the generated README to run a generated project's tests.

The template's GitHub workflow also installs and checks freshly generated DS
projects with both apps enabled and with both disabled, and builds the selected
app containers. Generated DS projects include their own test and lint workflow,
a JUnit summary, an issue form, a PR
template and a label setup command. The generated README explains the repository
conventions and the relationship to Shortcut.

The template CI also exercises the optional ML examples with synthetic data and
a local MLflow test store. It checks the PostHog examples using the real SDK and
a local HTTP receiver.
