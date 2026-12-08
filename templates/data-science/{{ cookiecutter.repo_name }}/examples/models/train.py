"""Tune a small synthetic regression model and save a new, self-contained bundle."""

import argparse
import hashlib
import json
import math
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

import joblib
from sklearn.datasets import make_regression
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def train(output_dir, alphas=(0.1, 1.0, 10.0), seed=42):
    """Select alpha using training folds, then evaluate once on a held-out test set."""
    if not alphas or any(not math.isfinite(alpha) or alpha <= 0 for alpha in alphas):
        raise ValueError("Alphas must be finite, positive numbers.")
    if output_dir.exists():
        raise FileExistsError(f"Choose a new run directory: {output_dir}")

    features, target = make_regression(
        n_samples=240, n_features=4, noise=10.0, random_state=seed
    )
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=seed
    )
    search = GridSearchCV(
        make_pipeline(StandardScaler(), Ridge()),
        {"ridge__alpha": list(alphas)},
        scoring="neg_mean_absolute_error",
        cv=KFold(n_splits=3, shuffle=True, random_state=seed),
        refit=True,
    )
    search.fit(x_train, y_train)
    baseline = DummyRegressor(strategy="mean").fit(x_train, y_train)
    metrics = {
        "cv_mae": float(-search.best_score_),
        "test_mae": float(
            mean_absolute_error(y_test, search.best_estimator_.predict(x_test))
        ),
        "baseline_test_mae": float(
            mean_absolute_error(y_test, baseline.predict(x_test))
        ),
    }
    trials = [
        {"alpha": parameters["ridge__alpha"], "cv_mae": float(-score)}
        for parameters, score in zip(
            search.cv_results_["params"], search.cv_results_["mean_test_score"]
        )
    ]
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
        )
        git_commit = commit.stdout.strip() if commit.returncode == 0 else None
        git_dirty = bool(status.stdout) if status.returncode == 0 else None
    except FileNotFoundError:
        git_commit, git_dirty = None, None

    versions = {
        package: version(package)
        for package in (
            "scikit-learn",
            "joblib",
            "numpy",
            "scipy",
            "narwhals",
            "threadpoolctl",
        )
    }
    manifest = {
        "parameters": {
            "seed": seed,
            "selected_alpha": search.best_params_["ridge__alpha"],
            "cv_folds": 3,
            "training_rows": len(y_train),
            "test_rows": len(y_test),
        },
        "metrics": metrics,
        "cv_trials": trials,
        "feature_names": [f"feature_{index}" for index in range(features.shape[1])],
        "data": {
            "source": "synthetic:sklearn.datasets.make_regression",
            "target_units": "arbitrary synthetic units",
            "sha256": hashlib.sha256(features.tobytes() + target.tobytes()).hexdigest(),
        },
        "code": {
            "git_commit": git_commit,
            "git_dirty": git_dirty,
            "training_script_sha256": hashlib.sha256(
                Path(__file__).read_bytes()
            ).hexdigest(),
        },
        "python": platform.python_version(),
        "versions": versions,
    }
    output_dir.mkdir(parents=True, exist_ok=False)
    joblib.dump(search.best_estimator_, output_dir / "model.joblib")
    manifest["model_sha256"] = hashlib.sha256(
        (output_dir / "model.joblib").read_bytes()
    ).hexdigest()
    (output_dir / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (output_dir / "requirements.txt").write_text(
        "".join(
            f"{package}=={number}\n" for package, number in sorted(versions.items())
        )
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--alphas", type=float, nargs="+", default=[0.1, 1.0, 10.0])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = train(args.output_dir, args.alphas, args.seed)
    print(
        json.dumps({"output_dir": str(args.output_dir), "metrics": result["metrics"]})
    )


if __name__ == "__main__":
    main()
