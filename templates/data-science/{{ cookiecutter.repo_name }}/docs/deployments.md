# Build and release containers

Keep this repository as the project grows. Add container publishing when it has
a deployable API, app or worker. A one-off analysis may never need it.

The ordinary [PR checks](../README.md#pull-request-checks) run from the start.
The container workflow is stored under `.github/workflow-templates/`, outside
GitHub's active `.github/workflows/` directory. It does not run until you
explicitly enable it.

## Choose the outputs

Use one image per deployable component. An API and a Streamlit app in the same
repository can use separate Dockerfiles and image names.

The workflow's matrix lists the outputs:

```yaml
matrix:
  include:
    - image: my-project-api
      dockerfile: app_fastapi/Dockerfile
    - image: my-project-streamlit
      dockerfile: app_streamlit/Dockerfile
```

Replace `my-project` with a unique project name using lowercase letters,
numbers and hyphens. Image names share a registry with other team projects.
Remove any row whose component does not exist, and add a row for another
deployable output when needed. These are examples even when the corresponding
app scaffolds were not selected during generation.

Paths are relative to the repository root. Every row uses the repository root
as its Docker build context. The supplied app Dockerfiles already follow this
convention. For another kind of output, provide its Dockerfile and commands
before enabling its row.

## Enable the workflow

1. Run `make setup`, commit `uv.lock`, and check `make check` and `make build`.
2. Build and try each selected container locally. For the supplied app scaffolds,
   use `make fastapi-build` / `make fastapi-run` or `make streamlit-build` /
   `make streamlit-run`. Stop them with the corresponding `-stop` command.
3. Copy the workflow, then edit the matrix in the new copy:

   ```bash
   cp .github/workflow-templates/build-containers.yml .github/workflows/build-containers.yml
   ```

4. Confirm `REGISTRY`. The template uses the team's existing registry,
   `ttdevopsukwdevacrhleml.azurecr.io`.
5. Before merging the enabling PR into `main`, arrange the registry's approved
   push credentials with the team owner or IT. Add `ACR_USERNAME` and
   `ACR_PASSWORD` under repository Settings → Secrets and variables → Actions.
   If the team already uses organisation secrets, grant access to this repository.
   These credentials are for publishing container images; the VM's Entra Blob
   permissions are separate. Keep their values out of Git and workflow files.
6. Review the PR that enables the workflow on `main`. Its container jobs build
   each image without signing into the registry or publishing. Confirm the
   selected outputs and Dockerfiles before merging.

Do this when the project is ready to publish images. The first merge into
`main` will publish them. Runtime settings and deployment are separate steps.

## What happens once enabled

| Event | Behaviour |
| --- | --- |
| PR into `dev` | Run the ordinary Project checks; no automatic container build |
| PR into `main` | Validate the locked project, then build each selected image without publishing |
| Push to `main` | Validate, build and publish each image to ACR |
| Manual run on `main` | Validate, build and publish each image |
| Manual run on another branch | Validate and build without publishing |

The manual Run workflow button is available after the workflow is on the
repository's default branch. See [GitHub's trigger documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow).

Validation runs `make check` and `make build` before the container jobs can
start. The ordinary Project checks workflow remains in place for PR test summaries.
The container workflow repeats validation so publishing depends on successful
checks within its own run.

Each matrix row builds once and, when publishing is allowed, pushes that build.
Images use `linux/amd64`, matching the current Container Apps target. Extend
validation with the component's startup, health and integration checks as its
behaviour develops.

Image tags include the source commit, for example:

```text
ttdevopsukwdevacrhleml.azurecr.io/my-project-api:sha-<full-commit-sha>
```

The workflow run summary also records the resulting `image@sha256:...` reference.
Use that digest for a release: rerunning a build of the same source can produce
a different image as its base image or build tools change.

## Optional builds on dev

Keep the default `main` triggers unless the project benefits from checking
containers earlier, such as when Dockerfiles or runtime dependencies change
frequently.

For an occasional check, use Actions → Build and publish containers → Run
workflow and select `dev`. The workflow must be present on that branch and the
default branch. A manual run on `dev` builds the images without publishing.

For automatic checks on PRs targeting `dev`, edit the enabled copy at
`.github/workflows/build-containers.yml`:

```yaml
on:
  pull_request:
    branches: [main, dev]
  push:
    branches: [main]
  workflow_dispatch:
```

This adds container checks to feature PRs targeting `dev`, alongside the release
PR checks targeting `main`. If the project also needs a build after each merge
into `dev`, add `dev` to `push.branches` too. Include `main` in both lists.

These trigger changes leave `PUBLISH_ALLOWED` restricted to `main`, so `dev`
builds require no registry credentials and publish no images. A deployed dev
environment would also need an explicit dev publishing policy and deployment
target. Keep publishing disabled for PR events when adding that separately.

## Release to Container Apps

Publishing an image makes it available in ACR. A release is a separate, deliberate
update of the relevant Container App.

For the first deployment, agree the app name, resource group, owner and ingress
with the team. Follow [the authentication guide](authentication.md) to arrange
employee sign-in or API access with IT. Configure the app's registry pull access,
its target port and runtime settings. The supplied API listens on `8000`;
Streamlit listens on `8501`. The workflow only needs registry push credentials
and does not receive deployment permissions.

For each release:

1. Choose a successful build from the reviewed `main` commit.
2. Copy the matching component's digest reference from its workflow summary.
3. Record the source commit, digest and configuration changes in the release PR
   or issue. Record the selected model version and hash too, if applicable.
4. Update the Container App's image through the team's agreed deployment process.
   Verify startup, authentication and a representative user action or API call.
5. Keep the previous image digest and any model/configuration versions so a
   rollback restores the complete working release.

For an existing app, you can update the image with Azure CLI. Sign into the
correct subscription and replace the capitalised values before running:

```bash
az containerapp update \
  --name YOUR_EXISTING_APP \
  --resource-group YOUR_RESOURCE_GROUP \
  --image 'YOUR_IMAGE_DIGEST_REFERENCE'
```

This updates the app and creates a revision; check traffic according to the
project's revision mode. To roll back, select the previous working revision or
update the image to the previous digest, restoring matching settings and model
versions too.

See [Container Apps container configuration](https://learn.microsoft.com/en-us/azure/container-apps/containers)
for image, registry and revision settings. Add deployment automation later when
the project needs it.

## Data, models and runtime secrets

The build context excludes `.env`, local data, `models/` and reference examples.
Load project data and selected models at runtime using the app's managed identity,
or deliberately include the specific approved artefact needed by the image.
Follow the [data guide](data.md) and [model guide](models.md) for versioned inputs
and access.

For an app that adopts PostHog, configure `POSTHOG_PROJECT_TOKEN` through a
Container App secret reference and `POSTHOG_HOST=https://eu.i.posthog.com` as a
runtime environment variable. Keep analytics and data credentials out of Docker
build arguments and image layers.
{% if cookiecutter.include_reference_examples == 'yes' %}
The [PostHog example](../examples/posthog/README.md) describes the shared event
schema and setup.
{% else %}
The template's optional PostHog example describes the shared event schema and
setup. Adopt it when the app needs usage tracking.
{% endif %}
