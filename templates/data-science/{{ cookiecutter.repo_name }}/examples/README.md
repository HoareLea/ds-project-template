# Reference examples

Run these from the project root after `make setup`. Adopt the code and dependencies
that the project needs as its requirements become clear.

| Example | What it demonstrates |
| --- | --- |
| [Blob files](blob/README.md) | Receive a delivery, fetch a working copy, process it locally and publish a versioned output |
| [Fabric query](fabric/README.md) | Query the team's Gold SQL endpoint using your Azure CLI sign-in |
| [Local model](models/README.md) | Tune a synthetic regression pipeline, save a versioned bundle and load it for prediction |
| [MLflow tracking](mlflow/README.md) | Run the same training on the VM and share experiment results in the team's Azure ML workspace |
| [PostHog events](posthog/README.md) | Track Streamlit sessions and selected API routes using the team's shared helper and event schema |

The [project data guide](../docs/data.md) describes setup and everyday transfers.
The [model guide](../docs/models.md) covers training, tracking and deployment choices.
Use the [project README](../README.md) for the repository's commands and team links.
