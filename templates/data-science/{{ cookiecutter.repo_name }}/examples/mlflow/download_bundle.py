"""Download a selected MLflow run's model bundle into a new local directory."""

import argparse
import json
import os
from pathlib import Path

import mlflow
import yaml
from mlflow import MlflowClient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tracking-uri", help="Override examples/mlflow/tracking.yaml")
    args = parser.parse_args()
    if args.output_dir.exists():
        parser.error("Choose a new output directory for the downloaded bundle.")
    config = yaml.safe_load(Path(__file__).with_name("tracking.yaml").read_text())
    tracking_uri = args.tracking_uri or config["tracking_uri"]
    os.environ.setdefault("AZURE_TOKEN_CREDENTIALS", "AzureCliCredential")
    client = MlflowClient(tracking_uri=tracking_uri)
    run = client.get_run(args.run_id)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    # The native run-artifact URI works with Azure ML's classic artifact service.
    directory = mlflow.artifacts.download_artifacts(
        artifact_uri=run.info.artifact_uri.rstrip("/") + "/model_bundle",
        dst_path=str(args.output_dir),
    )
    print(json.dumps({"model_dir": directory, "run_id": args.run_id}))


if __name__ == "__main__":
    main()
