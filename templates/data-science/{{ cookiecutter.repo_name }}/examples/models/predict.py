"""Load a trusted model bundle and predict one row in its documented feature order."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import joblib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--features", type=float, nargs="+", required=True)
    args = parser.parse_args()
    manifest = json.loads((args.model_dir / "run.json").read_text())
    if len(args.features) != len(manifest["feature_names"]):
        parser.error(f"Provide features in this order: {manifest['feature_names']}")
    if not all(math.isfinite(value) for value in args.features):
        parser.error("Features must be finite numbers.")
    path = args.model_dir / "model.joblib"
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["model_sha256"]:
        raise ValueError("The model hash does not match the bundle manifest.")
    model = joblib.load(path)
    print(json.dumps({"prediction": float(model.predict([args.features])[0])}))


if __name__ == "__main__":
    main()
