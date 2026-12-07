"""Train on this machine and log tuning results and the model bundle to MLflow."""

import argparse
import json
import os
from pathlib import Path

import mlflow
import yaml

from examples.models.train import train


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tracking-uri", help="Override examples/mlflow/tracking.yaml")
    parser.add_argument(
        "--experiment-name", help="Override the configured project experiment"
    )
    parser.add_argument("--alphas", type=float, nargs="+", default=[0.1, 1.0, 10.0])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.output_dir.exists():
        parser.error("Choose a new output directory for each run.")
    config = yaml.safe_load(Path(__file__).with_name("tracking.yaml").read_text())
    tracking_uri = args.tracking_uri or config["tracking_uri"]
    experiment = args.experiment_name or config["experiment_name"]
    # Keep this interactive VM example on the same sign-in as the data commands.
    os.environ.setdefault("AZURE_TOKEN_CREDENTIALS", "AzureCliCredential")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=args.output_dir.name) as run:
        result = train(args.output_dir, args.alphas, args.seed)
        mlflow.log_params(result["parameters"])
        mlflow.log_metrics(result["metrics"])
        mlflow.set_tags(
            {
                "training_data_sha256": result["data"]["sha256"],
                "git_commit": result["code"]["git_commit"] or "uncommitted",
                "git_dirty": str(result["code"]["git_dirty"]),
            }
        )
        for trial in result["cv_trials"]:
            with mlflow.start_run(run_name=f"alpha-{trial['alpha']}", nested=True):
                mlflow.log_param("alpha", trial["alpha"])
                mlflow.log_metric("cv_mae", trial["cv_mae"])
        mlflow.log_artifacts(str(args.output_dir), artifact_path="model_bundle")
        tracking = {
            "tracking_uri": tracking_uri,
            "experiment_id": run.info.experiment_id,
            "run_id": run.info.run_id,
        }
    (args.output_dir / "tracking.json").write_text(
        json.dumps(tracking, indent=2) + "\n"
    )
    print(json.dumps(tracking))


if __name__ == "__main__":
    main()
