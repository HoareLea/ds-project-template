# Train, save and load a model locally

This example generates 240 synthetic rows with four numeric features and a target
in arbitrary units. It makes no network requests. Run commands from the project
root after `make setup`.

## Train a baseline and tune a pipeline

```bash
uv run --with-requirements examples/models/requirements.txt \
  python -m examples.models.train --output-dir models/local-demo/run-001
```

The script holds out 20% of the rows, then compares three Ridge alpha values using
three-fold cross-validation on the remaining data. A pipeline fits scaling inside
each training fold. It refits the selected pipeline on the training data and
evaluates it once on the held-out test set, alongside a mean-prediction baseline.

The new output directory contains:

| File | Purpose |
| --- | --- |
| `model.joblib` | Fitted scaler and estimator together |
| `run.json` | Metrics, tuning results, feature order, input/code/model hashes, Git state and versions |
| `requirements.txt` | Exact versions of the model's Python dependencies |

The script refuses to reuse an existing output directory. Use a fresh run ID when
repeating it. A null Git commit means the project has no commit yet. Dirty Git
state means the commit alone cannot reproduce the current code. Commit the real
project code and lockfile before publishing a model.

## Load the bundle and predict

```bash
uv run --with-requirements models/local-demo/run-001/requirements.txt \
  python -m examples.models.predict \
  --model-dir models/local-demo/run-001 --features 0.2 -0.1 0.4 1.0
```

The four values correspond to `feature_0` through `feature_3`. The prediction script
checks the feature count, finite values and model hash before loading the pipeline.
Load only trusted bundles. Joblib uses pickle-based deserialization, which can
execute code. A matching hash verifies consistency with the manifest, not trust
in whoever produced it. Use the recorded Python/dependency versions for loading.
[Persistence guidance](https://scikit-learn.org/stable/model_persistence.html)

## Adopt it in a project

Add `scikit-learn` and `joblib` with `uv add` and commit the updated lockfile. Move
the useful training code into `src/`, replace the synthetic generator with a
versioned project dataset and record its source URI, units and hash. Choose the
split, tuning space, metrics and baseline for the actual problem.

Publish the selected bundle using the [model workflow](../../docs/models.md):

```bash
make data-push SOURCE=models/local-demo/run-001 DEST=models/local-demo/v001
```

An API can load the same fitted pipeline once at startup and call `predict` for
validated inputs. No Azure ML deployment component is needed. Follow the
[MLflow example](../mlflow/README.md) when runs need shared tracking.
