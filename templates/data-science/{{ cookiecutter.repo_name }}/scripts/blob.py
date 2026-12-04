"""Copy project files using the configured Blob URL and the Azure CLI sign-in."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import quote, urlsplit

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def blob_url(relative_path=""):
    with (PROJECT_ROOT / "conf/storage.yaml").open() as config_file:
        config = yaml.safe_load(config_file) or {}
    if not isinstance(config, dict):
        raise ValueError("conf/storage.yaml must contain a blob_project_url setting.")
    root = config.get("blob_project_url", "")
    if not isinstance(root, str) or not root:
        raise ValueError("Set blob_project_url in conf/storage.yaml first.")
    location = urlsplit(root)
    if (
        location.scheme != "https"
        or not location.hostname
        or not location.path.strip("/")
        or location.username
        or location.password
        or location.query
        or location.fragment
    ):
        raise ValueError(
            "blob_project_url must be an HTTPS container/prefix URL without credentials."
        )
    if relative_path:
        parts = relative_path.rstrip("/").split("/")
        if any(part in ("", ".", "..") for part in parts) or any(
            char in relative_path for char in (":", "\\", "*", "?", "#")
        ):
            raise ValueError(
                "Use a relative Blob path, such as raw/dataset/delivery-001."
            )
        return root.rstrip("/") + "/" + quote("/".join(parts), safe="/")
    return root.rstrip("/")


def local_path(value):
    if "://" in value:
        raise ValueError("The local path must be a file or directory, not a URL.")
    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


def azcopy_environment(account):
    environment = dict(os.environ)
    user = account.get("user", {})
    if user.get("name") in ("systemAssignedIdentity", "userAssignedIdentity"):
        # AzCopy's Azure CLI login passes a tenant, which CLI managed identities reject.
        environment["AZCOPY_AUTO_LOGIN_TYPE"] = "MSI"
        for setting in (
            "AZCOPY_TENANT_ID",
            "AZCOPY_MSI_CLIENT_ID",
            "AZCOPY_MSI_OBJECT_ID",
            "AZCOPY_MSI_RESOURCE_STRING",
        ):
            environment.pop(setting, None)
        if user["name"] == "userAssignedIdentity":
            kind, _, identity = user.get("assignedIdentityInfo", "").partition("-")
            setting = {
                "MSIClient": "AZCOPY_MSI_CLIENT_ID",
                "MSIResource": "AZCOPY_MSI_RESOURCE_STRING",
            }.get(kind)
            if not setting or not identity:
                raise ValueError(
                    "Sign in to Azure CLI using the managed identity's client ID."
                )
            environment[setting] = identity
    else:
        tenant = account.get("tenantId")
        if not tenant:
            raise ValueError("No active Azure tenant. Sign in with az login first.")
        environment.update(AZCOPY_AUTO_LOGIN_TYPE="AZCLI", AZCOPY_TENANT_ID=tenant)
    return environment


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "pull", "push"))
    parser.add_argument("--source", default=os.environ.get("SOURCE") or None)
    parser.add_argument("--dest", default=os.environ.get("DEST") or None)
    args = parser.parse_args(argv)

    if args.action == "list":
        command = ["azcopy", "list", blob_url(args.source or "")]
    else:
        if args.action == "pull" and not (args.source or args.dest):
            args.source, args.dest = "raw", "data/01_raw"
        if not args.source or not args.dest:
            parser.error("Specify both SOURCE and DEST (or --source and --dest).")
        if args.action == "pull":
            source = blob_url(args.source)
            destination = local_path(args.dest)
            destination.parent.mkdir(parents=True, exist_ok=True)
        else:
            source = local_path(args.source)
            if not source.exists():
                raise ValueError(f"Local source does not exist: {source}")
            destination = blob_url(args.dest)
        command = [
            "azcopy",
            "copy",
            str(source),
            str(destination),
            "--recursive=true",
            "--as-subdir=false",
            "--overwrite=false",
        ]

    account = subprocess.run(
        ["az", "account", "show", "--output", "json"],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    environment = azcopy_environment(json.loads(account.stdout))
    subprocess.run(command, cwd=PROJECT_ROOT, env=environment, check=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from error
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise SystemExit(str(error)) from error
