# Repository lessons

## 2026-12-04 — Documentation ownership

- Use the team's live Data Team Projects SharePoint folder for current team processes and project documents. The entry link is recorded in the root and generated READMEs.
- Keep practical project instructions in the generated DS README and `docs/data.md`, including when agent scaffolding is disabled. Team-wide process documents belong in SharePoint.
- Use `data_team_projects` as a read-only reference for background understanding. Scope edits and generated runbook links to this repository and SharePoint.

## 2026-12-04 — Generated project instructions

- Write generated guides for contributors whose generator has already run. Explain how to fill in configuration only when it was left blank.
- Reuse the Blob URL in `conf/storage.yaml` through the project's Make commands. Keep AzCopy authentication settings inside the helper instead of asking users to duplicate configuration in each shell.

## 2026-12-04 — Live Azure verification

- Test Blob workflows with a disposable private container and synthetic files when authorised. Simulated commands verify wiring, but do not establish working authentication, permissions or transfer behaviour.
- Container creation does not establish Blob data access through Entra. Existing management permissions can allow account-key access while direct Entra access lacks a Blob data role. Compare the actual authentication methods before asking for permission changes, and describe a failed authentication route precisely.
- AzCopy's Azure CLI authentication can fail for CLI managed-identity accounts because it passes a tenant. Use AzCopy's managed-identity authentication with the identity selected in the CLI profile, and test that path explicitly.

## 2026-12-04 — MLflow service compatibility

- Verify logging and model retrieval against Azure ML. Successful package imports and writes do not prove that all client read APIs are supported by the workspace.
- For classic run artefacts with MLflow 3, use the run's native artifact URI through the public artifacts API. Generic run-artifact browsing can call unsupported logged-model endpoints.

## 2026-12-07 — PostHog example verification

- Exercise the real SDK transport and application lifecycles. Match the pinned SDK's wire protocol and check its delivery-error callback; an HTTP 200 alone does not establish delivery success for every protocol.
- Check Streamlit reruns and separate sessions with one cached client. Keep generated session identity in Session State and avoid storing request-specific identity on a shared client.

## 2026-12-07 — Current cross-repository conventions

- Check the current GitHub implementations when local sibling checkouts lack the requested features. Inspect connector structured results as well as text status messages.
- Fabric Utility Uploader, Peak Analysis Tool and Cascade API share an identical `product_analytics.py` on their current default branches. Align the template's helper interface, event/property contract and anonymous identity policy with that shared implementation rather than introducing a parallel variant.

## 2026-12-08 — Container build scope

- Default automatic container builds to PRs into `main` and pushes to `main`. PRs into `dev` run the ordinary tests and lint. Document how projects can opt into dev build checks while keeping image publishing restricted to `main`.

## 2026-12-08 — Generated app titles

- Use the data-science template’s `string_literal` filter for user text in Python, TOML and YAML. Round-trip quotes and non-BMP characters through the generated apps and configuration parsers. Compiling Python alone misses corrupted string values.
