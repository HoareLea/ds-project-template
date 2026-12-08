# Work with models

Use the same repository as a model moves from an experiment into a deployed tool.
Add tracking or remote execution when the work needs it.

| Situation | Expected approach |
| --- | --- |
| A small model or one-off analysis | Train on the VM, evaluate against a baseline and save a versioned local bundle |
| Repeated experiments or shared tuning work | Keep training on the VM and log parameters, metrics and selected artefacts to the team's Azure ML workspace using MLflow |
| Training needs more compute or unattended scheduling | Adopt an Azure ML command job, then a sweep if parallel tuning is useful |
| A project needs managed model lifecycle features | Consider the Azure ML model registry and managed endpoints |

## Train and save locally

Keep reusable training and preprocessing in `src/{{ cookiecutter.package_name }}/`.
Fetch a specific input version using [the data workflow](data.md), and write each
training run into a fresh directory under the ignored `models/` folder.

Split the data before fitting preprocessing. Tune against validation data or
cross-validation folds within the training set. Evaluate the selected model once
against a held-out test set and compare it with a simple baseline. Use a split
that matches the problem, such as a time-based or site-based split when rows are
related. A random split is used only for the independent synthetic example.

Save the fitted preprocessing and estimator together, plus the input feature
order, parameters, evaluation metrics, input URI/version and hash, Git commit,
dependency versions and the model hash. Commit the producing code and dependency
lockfile before a run that needs to be reproducible. Record uncommitted work when
exploring, and rerun from committed code before publishing a selected model.

{% if cookiecutter.include_reference_examples == 'yes' %}
The [local model example](../examples/models/README.md) tunes and saves a small
regression pipeline, then loads it for prediction. It runs without Azure or MLflow.
{% else %}
The template's optional reference examples include a local training and prediction
walkthrough. They can be copied into this repository later.
{% endif %}

## Track experiments while training on the VM

MLflow sends run records to a tracking service. The training process and its data
stay on the VM. An Azure ML workspace provides that service, so the usual workflow
does not require a pipeline, environment registration, compute cluster or job
submission.

Use one experiment name per project. Log each run's parameters, validation/test
metrics and provenance, and upload the small artefacts that should be shared.
The chosen model bundle can be a run artefact. Keep input datasets in their
original source or project Blob container and log their version and hash.
Check that an artefact is appropriate to share before logging it.

The existing team workspace is `ttdevopsukwdevmlw-hleml`, in resource group
`ttdevopsukwdevrg-hleml`, subscription `ttdevopsukdev`. An Azure ML workspace role
such as AzureML Data Scientist or Contributor is needed for experiment tracking.
Workspace tracking permissions are separate from the Blob data role used by
`make data-pull` and `make data-push`.

{% if cookiecutter.include_reference_examples == 'yes' %}
Follow the [MLflow example](../examples/mlflow/README.md) for the configured
workspace URL, exact commands, and how to view the results.
{% else %}
The template's optional MLflow reference example provides the workspace settings
and commands. Adopt it when shared tracking becomes useful.
{% endif %}

The integration needs `mlflow-skinny` and the `azureml-mlflow` adapter. Add them to
the project and commit `uv.lock` when adopting tracking. The full Azure ML SDK is
unnecessary for this workflow. See [Azure ML tracking configuration](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-use-mlflow-configure-tracking).

## Publish and deploy a selected model

Agree the model's feature contract and acceptance checks before promoting it.
Publish a selected bundle to `models/<model-name>/<version>/` in the project's
private Blob container using the data commands. Keep ordinary trial bundles local
or in their MLflow run. Record the published URI and hash alongside the producing
commit and, if tracked, its MLflow run ID.

For a Container App API, choose either to include the selected model in the image
or fetch its explicit version at startup using the app's managed identity with
Storage Blob Data Reader access. Pin the model version and dependencies, load the
pipeline once during startup and validate incoming feature names, order and values.
Keep the image digest and model version together in the release record so a
rollback restores both. The generated `.dockerignore` excludes `models/`, so
bundling a model requires deliberately adding the selected build input.

Logging a model to MLflow records an artefact. Deploying it is a separate release
step. A model registry or managed ML endpoint becomes useful when a project needs
central registration, promotion controls or dedicated model serving features.
Follow [the deployment guide](deployments.md) to enable container builds and
record the selected image digest alongside the model version.

## Optional remote training and managed serving

When the VM is insufficient, reuse the existing training entry point in an
[Azure ML command job](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-train-model).
Declare its inputs, outputs, environment and compute explicitly. For a remote
[hyperparameter sweep](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-tune-hyperparameters),
set a trial budget, concurrency limit and compute limits. Those options are added
to the project when needed.

For managed serving, start with the
[Azure ML model registry](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-manage-models-mlflow)
and [managed online endpoints](https://learn.microsoft.com/en-us/azure/machine-learning/concept-endpoints-online).
The ordinary Container App deployment remains suitable for a small model API.
