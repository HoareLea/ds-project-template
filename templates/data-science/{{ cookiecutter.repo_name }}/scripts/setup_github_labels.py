"""Create or update this repository's team labels using an authenticated gh CLI."""

import json
import subprocess
from pathlib import Path


def main():
    project = Path(__file__).resolve().parents[1]
    labels = json.loads((project / ".github/labels.json").read_text())
    for label in labels:
        subprocess.run(
            [
                "gh",
                "label",
                "create",
                label["name"],
                "--color",
                label["color"],
                "--description",
                label["description"],
                "--force",
            ],
            cwd=project,
            check=True,
        )


if __name__ == "__main__":
    main()
