# Add explicit product events with PostHog

These examples use the same `product_analytics.py` as Fabric Utility Uploader,
Peak Analysis Tool and Cascade API. They run independently of the optional app
scaffolds. Tracking stays disabled until configured.

## Configure this project

Use the team's existing **EU PostHog project** so these events appear alongside
the other apps. Obtain its **project token** from the project settings or the
team's existing deployment configuration. A personal API key is not used for
event capture.

Add these settings to the ignored `.env` at the repository root. The provided
`.env.example` lists the same fields without credentials. Add them to your
existing file when it already contains other project settings.

```dotenv
POSTHOG_PROJECT_TOKEN=your_shared_project_token
POSTHOG_HOST=https://eu.i.posthog.com
```

Both settings are required. Without either, no SDK client is created. Restart
the app after changing them. The examples load `.env` without overriding
environment variables supplied by the deployment. Keep real credentials out of
Git. Leave tracking disabled for ordinary local development to avoid adding
test usage to the shared dashboards.

## Try Streamlit

After `make setup`, run this command from the repository root:

```bash
uv run --with-requirements examples/posthog/streamlit-requirements.txt \
  python -m streamlit run examples/posthog/streamlit_app.py
```

The helper caches a client per app in each server process. Each Streamlit browser
session gets a random UUID in Session State. Opening the session sends
`app_opened` once. Ordinary script reruns keep that ID and do not count as new
opens. Clicking **Run calculation** sends `analysis_started`, then
`calculation_completed` if the calculation succeeds.

When adopting this in an authenticated app, clear business state on logout but
preserve the `_product_analytics_<app_id>` Session State entry. This matches the
other apps' anonymous session policy. Never substitute a username, email address
or authentication ID. These IDs count browser sessions, not individual people.

## Try FastAPI

```bash
uv run --with-requirements examples/posthog/api-requirements.txt \
  python -m uvicorn examples.posthog.api:app --reload
```

In another terminal:

```bash
curl --fail http://127.0.0.1:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"values": [1, 2, 3]}'
```

The response is `{"total": 6.0}`. Each request to the selected `/calculate`
route sends `api_request`, including validation failures and errors. Health
checks, documentation and unknown routes are excluded. In a real API, explicitly
list the routes worth counting and leave polling routes out.

The middleware records the resolved route template, HTTP method, response status
and duration. It generates a fresh anonymous ID per request; it does not read
identity from request headers, bodies or authentication.

The helper starts the native asynchronous SDK during startup and drains its queue
during shutdown. It wraps the existing FastAPI lifespan, preserving the app's
model, database and other setup. Analytics errors do not change the API response.
Shutdown waits at most three seconds; delivery is best effort.

## Events and dashboard fields

| Event | When | Event properties |
| --- | --- | --- |
| `app_opened` | A Streamlit session first opens | `session_id` |
| `analysis_started` | The Streamlit calculation begins | `session_id`, `analysis_type=template` |
| `calculation_completed` | The Streamlit calculation succeeds | `session_id`, `analysis_type=template`, `duration_ms` |
| `api_request` | A selected API request finishes | `endpoint`, `http_method`, `status_code`, `duration_ms` |

Every event also has stable `app` and `app_id` properties:

| Component | `app` | `app_id` |
| --- | --- | --- |
| Streamlit | {{ cookiecutter.project_name }} | {{ cookiecutter.repo_name }}-streamlit |
| API | {{ cookiecutter.project_name }} API | {{ cookiecutter.repo_name }}-api |

Keep these identifiers stable after deployment. Shared dashboards that group by
`app` can include the new labels. If an insight filters on a fixed list of app
names, add this app to that filter. Using the same project and event names does
not automatically update a fixed filter.

The helper allowlists event names, property names and operation labels. It
disables GeoIP enrichment and person-profile creation, and filters SDK-added
properties as well as supplied properties. Never send readings, filenames,
emails, tokens, request payloads or query strings. Use an existing approved
operation label where it fits. Coordinate additions to the shared allowlists
across repos rather than creating a separate schema.

For a deliberate live check, configure the shared project, then filter PostHog's
live events by this component's `app_id`. Open a Streamlit session, rerun it and
click **Run calculation**. Check the three expected event names and stable
`session_id`. Call the API calculation and health endpoint; only the calculation
route should appear. Check the `app`, `app_id`, timing and status fields before
adding the app to the shared dashboards.

## Adopt the useful parts

For Streamlit, add the SDK to the project's locked dependencies:

```bash
uv add --requirements examples/posthog/requirements.txt
```

For FastAPI, include the asynchronous SDK support:

```bash
uv add 'posthog[async]==7.91.1'
```

Copy `product_analytics.py` unchanged into
`src/{{ cookiecutter.package_name }}/utils/product_analytics.py` and update the
example's import to that path. Use `StreamlitAnalytics` with Session State or
call `instrument_fastapi` once during app construction, passing the stable app
identifiers and selected routes. Load environment configuration before startup.
The examples pin the same SDK version as Peak Analysis Tool and Cascade API;
the API requirement adds its async extra. The template's base project does not
install PostHog.

Set the same two variables on the deployed app. Reference the project token
through a Container App secret; do not bake it into an image or Docker build
argument. Commit dependency/lockfile changes and document the chosen routes,
actions and dashboard filters.

The shared helper was copied from
[Fabric Utility Uploader](https://github.com/HoareLea/fabric_utility_uploader/blob/a2fbf018fb77cdd29ce27d2ce11c92d01a69016e/src/fabric_utility_uploader/product_analytics.py)
(Git blob `8055ccb240e60685752ae9bc1b5c3ecdcad28fb7`), also present in Peak
Analysis Tool and Cascade API. This template adds a shutdown fix for synchronous
clients. A worker starts with the client so that process exit can drain queued
events with a three-second wait. The event names, properties and identifiers
follow the shared contract. Carry the shutdown fix across when updating the
other copies and run the SDK, privacy and lifecycle checks.
