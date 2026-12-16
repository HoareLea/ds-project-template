"""Run the optional ML examples against real local training and an MLflow file store."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import mlflow
from mlflow import MlflowClient


def main():
    project = Path(sys.argv[1]).resolve()
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    environment = dict(
        os.environ, MLFLOW_ALLOW_FILE_STORE="true", MLFLOW_DISABLE_AGENT_HINT="1"
    )

    def run(module, *arguments, success=True):
        result = subprocess.run(
            [sys.executable, "-m", module, *map(str, arguments)],
            cwd=project,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        if success:
            assert result.returncode == 0, result.stdout + result.stderr
        else:
            assert result.returncode != 0, result.stdout
        return result

    with tempfile.TemporaryDirectory(
        prefix="example-check-", dir=project / "models"
    ) as temporary:
        root = Path(temporary)
        bundle = root / "local"
        run("examples.models.train", "--output-dir", bundle)
        manifest = json.loads((bundle / "run.json").read_text())
        best_trial = min(manifest["cv_trials"], key=lambda trial: trial["cv_mae"])
        assert manifest["parameters"]["selected_alpha"] == best_trial["alpha"]
        assert (
            manifest["metrics"]["test_mae"] < manifest["metrics"]["baseline_test_mae"]
        )
        assert (
            manifest["parameters"]["training_rows"]
            + manifest["parameters"]["test_rows"]
            == 240
        )
        assert (bundle / "requirements.txt").read_text()
        original = {file.name: file.read_bytes() for file in bundle.iterdir()}
        run("examples.models.train", "--output-dir", bundle, success=False)
        assert original == {file.name: file.read_bytes() for file in bundle.iterdir()}

        prediction = run(
            "examples.models.predict",
            "--model-dir",
            bundle,
            "--features",
            "0.2",
            "-0.1",
            "0.4",
            "1.0",
        )
        assert isinstance(json.loads(prediction.stdout)["prediction"], float)
        for features, message in (
            (["1", "2"], "Provide features"),
            (["1", "2", "3", "nan"], "finite"),
        ):
            failure = run(
                "examples.models.predict",
                "--model-dir",
                bundle,
                "--features",
                *features,
                success=False,
            )
            assert message in failure.stderr
        (bundle / "model.joblib").write_bytes(b"damaged synthetic model")
        failure = run(
            "examples.models.predict",
            "--model-dir",
            bundle,
            "--features",
            "0",
            "0",
            "0",
            "0",
            success=False,
        )
        assert "hash does not match" in failure.stderr
        (bundle / "model.joblib").write_bytes(original["model.joblib"])
        for alpha in ("0", "nan"):
            invalid = root / ("invalid-" + alpha)
            run(
                "examples.models.train",
                "--output-dir",
                invalid,
                "--alphas",
                alpha,
                success=False,
            )
            assert not invalid.exists()

        tracked = root / "tracked"
        uri = (root / "mlruns").as_uri()
        run(
            "examples.mlflow.track_training",
            "--output-dir",
            tracked,
            "--tracking-uri",
            uri,
            "--experiment-name",
            "template-verification",
        )
        info = json.loads((tracked / "tracking.json").read_text())
        tracked_manifest = json.loads((tracked / "run.json").read_text())
        client = MlflowClient(tracking_uri=uri)
        parent = client.get_run(info["run_id"])
        assert parent.info.status == "FINISHED"
        assert parent.data.metrics == tracked_manifest["metrics"]
        assert (
            float(parent.data.params["selected_alpha"])
            == tracked_manifest["parameters"]["selected_alpha"]
        )
        children = client.search_runs(
            [info["experiment_id"]],
            filter_string=f"tags.mlflow.parentRunId = '{info['run_id']}'",
        )
        assert len(children) == 3
        assert all(child.info.status == "FINISHED" for child in children)
        assert {float(child.data.params["alpha"]) for child in children} == {
            0.1,
            1.0,
            10.0,
        }
        artifact_uri = parent.info.artifact_uri.rstrip("/") + "/model_bundle"
        assert {
            Path(item.path).name
            for item in mlflow.artifacts.list_artifacts(artifact_uri=artifact_uri)
        } == {"model.joblib", "run.json", "requirements.txt"}
        downloaded_info = run(
            "examples.mlflow.download_bundle",
            "--run-id",
            info["run_id"],
            "--tracking-uri",
            uri,
            "--output-dir",
            root / "downloaded",
        )
        model_dir = Path(json.loads(downloaded_info.stdout)["model_dir"])
        downloaded = model_dir / "model.joblib"
        assert (
            hashlib.sha256(downloaded.read_bytes()).hexdigest()
            == tracked_manifest["model_sha256"]
        )
        run(
            "examples.models.predict",
            "--model-dir",
            model_dir,
            "--features",
            "0",
            "0",
            "0",
            "0",
        )
        print(
            "Local training, prediction, input checks, bundle preservation and MLflow run/artifact checks passed."
        )


if __name__ == "__main__":
    main()
