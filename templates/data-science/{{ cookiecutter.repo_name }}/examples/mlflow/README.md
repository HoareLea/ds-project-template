# Track VM training in Azure ML with MLflow

This runs the [same local trainer](../models/README.md) on your machine and sends
run records to the existing team's Azure ML workspace. It does not submit remote
training jobs. Run commands from the project root after `make setup`.

## Check the destination and sign in

`examples/mlflow/tracking.yaml` contains the verified tracking URI for workspace
`ttdevopsukwdevmlw-hleml` and an experiment name matching this repository. Keep that
project experiment name for related runs. Change the settings if the project has
an agreed alternative workspace. These are service identifiers, not credentials.

```bash
az login
az account set --subscription ttdevopsukdev
```

Your account needs experiment/job permissions on the workspace, normally through
AzureML Data Scientist or Contributor. Access to project Blob files uses a
separate Blob data role. See [workspace permissions](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-use-mlflow-configure-tracking#configure-authorization-and-permission-levels).

## Train and log

```bash
uv run --with-requirements examples/mlflow/requirements.txt \
  python -m examples.mlflow.track_training \
  --output-dir models/tracked-demo/run-001
```

The optional requirements pin a tested combination of MLflow, the Azure adapter
and Azure Identity. They import successfully with Python 3.14. The script defaults
Azure Identity's `AZURE_TOKEN_CREDENTIALS` selection to `AzureCliCredential`, so
the adapter uses the current CLI sign-in. An explicitly configured credential
selection is respected. [Credential selection](https://learn.microsoft.com/en-us/azure/developer/python/sdk/authentication/credential-chains#use-a-specific-credential)

The script creates one parent run with the selected parameters, evaluation
metrics, Git/data tags and model bundle under `model_bundle/`. Three child runs
record the candidate alpha values and cross-validation scores. The held-out test
set is evaluated after selection. The local bundle also receives `tracking.json`
with the tracking URI, experiment ID and parent run ID.

Open [Azure ML studio](https://ml.azure.com/), choose `ttdevopsukwdevmlw-hleml`, then
open Jobs and select this project's experiment. Compare the child runs' `cv_mae`
scores, inspect the parent's `test_mae` against `baseline_test_mae`, and open its
artefacts to find the selected bundle. A larger score is worse for both MAE metrics.
The script also prints the parent run ID.

Use a fresh output directory for another run, for example:

```bash
uv run --with-requirements examples/mlflow/requirements.txt \
  python -m examples.mlflow.track_training \
  --output-dir models/tracked-demo/run-002 --alphas 0.01 0.1 1.0
```

Keep the test set for final evaluation in real work. Use cross-validation results
for repeated tuning, and obtain a fresh final holdout if repeated inspection of
test results has influenced decisions.

## Retrieve a selected bundle

Copy the parent run ID printed by the training command or stored in `tracking.json`:

```bash
uv run --with-requirements examples/mlflow/requirements.txt \
  python -m examples.mlflow.download_bundle \
  --run-id PARENT_RUN_ID --output-dir models/downloaded/run-001
```

The command prints the downloaded `model_dir`. Use that path with the local
prediction example, and its saved requirements for the model's dependencies.
It refuses to reuse an existing output directory.

This uses the run's native artifact URI through the public MLflow artifacts API.
Azure ML currently supports the classic run-artifact service. MLflow 3's generic
run-artifact browser can also call newer logged-model APIs that the workspace
does not provide. The example's download command uses the classic artifact URI.
[Artifact API](https://mlflow.org/docs/latest/api_reference/python_api/mlflow.artifacts.html)

## Adopt it in a project

Add the tracking requirements to the project and commit `uv.lock`:

```bash
uv add --requirements examples/mlflow/requirements.txt
```

Keep training logic independent of MLflow, and add logging around the useful
training entry point. The adapter's tested version supports the pinned MLflow
version, so check compatibility together when upgrading.

Log approved model artefacts and provenance. Keep source datasets in their normal
storage and record their version/hash. This example logs the selected bundle as
ordinary run artefacts. Its prediction command works without an MLflow runtime.
Follow [the model workflow](../../docs/models.md) for publication and deployment.
