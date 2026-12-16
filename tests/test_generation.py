"""Exercise both starters through Cookiecutter's normal generation entry points."""

import ast
import csv
import hashlib
import itertools
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

try:
    import tomllib
except ModuleNotFoundError:  # Python versions below 3.11.
    import tomli as tomllib

import yaml
from click.testing import CliRunner
from cookiecutter.cli import main
from cookiecutter.exceptions import FailedHookException
from cookiecutter.main import cookiecutter

REPOSITORY = Path(__file__).resolve().parents[1]


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.temporary_root = Path(temporary_directory.name)
        self.config = {
            "cookiecutters_dir": str(self.temporary_root / "cache"),
            "replay_dir": str(self.temporary_root / "replay"),
        }

    def generate(self, directory=None, **context):
        output = tempfile.TemporaryDirectory(dir=self.temporary_root)
        self.addCleanup(output.cleanup)
        return Path(
            cookiecutter(
                str(REPOSITORY),
                directory=directory,
                no_input=True,
                extra_context=context,
                output_dir=output.name,
                default_config=self.config,
            )
        )

    def assert_rendered_python(self, project):
        for path in project.rglob("*.py"):
            with self.subTest(file=path.relative_to(project)):
                ast.parse(path.read_text())

    def test_root_defaults_to_data_science(self):
        project = self.generate(project_name="Example Analysis")

        self.assertEqual(project.name, "example_analysis")
        self.assertEqual((project / ".python-version").read_text().strip(), "3.14")
        self.assertTrue((project / "src/example_analysis").is_dir())
        self.assertTrue((project / "AGENTS.md").is_file())
        self.assertTrue((project / "tests/test_utils.py").is_file())
        self.assertTrue((project / "docs/data.md").is_file())
        self.assertTrue((project / "docs/models.md").is_file())
        self.assertFalse((project / "app_streamlit").exists())
        self.assertFalse((project / "app_fastapi").exists())
        self.assertFalse((project / "assets").exists())
        self.assertFalse((project / "examples").exists())
        self.assertFalse((project / ".streamlit").exists())
        self.assertFalse((project / "azureml").exists())
        self.assertFalse((project / "src/example_analysis/utils/azure_ml.py").exists())
        self.assertFalse((project / "src/example_analysis/utils/db.py").exists())
        self.assertNotIn("azure-ai-ml", (project / "pyproject.toml").read_text())
        self.assertEqual(
            yaml.safe_load((project / "conf/storage.yaml").read_text()),
            {"blob_project_url": ""},
        )
        for stage in ("01_raw", "02_intermediate", "03_model_input", "04_model_output"):
            self.assertTrue((project / "data" / stage / ".gitkeep").is_file())
        self.assert_rendered_python(project)

    def test_app_and_agent_options_are_independent(self):
        for streamlit, fastapi, agents in itertools.product(("no", "yes"), repeat=3):
            with self.subTest(streamlit=streamlit, fastapi=fastapi, agents=agents):
                project = self.generate(
                    "templates/data-science",
                    include_streamlit_app=streamlit,
                    include_fastapi_app=fastapi,
                    include_agent_scaffolding=agents,
                )
                self.assertEqual(
                    (project / "app_streamlit").exists(), streamlit == "yes"
                )
                self.assertEqual((project / "assets").exists(), streamlit == "yes")
                self.assertEqual((project / ".streamlit").exists(), streamlit == "yes")
                self.assertEqual((project / "app_fastapi").exists(), fastapi == "yes")
                for name in ("AGENTS.md", "CONTEXT.md", "docs/adr", "tasks"):
                    self.assertEqual((project / name).exists(), agents == "yes")
                self.assertTrue((project / "docs/data.md").is_file())
                readme = (project / "README.md").read_text()
                self.assertEqual("## Streamlit" in readme, streamlit == "yes")
                self.assertEqual("## FastAPI" in readme, fastapi == "yes")
                self.assert_rendered_python(project)

    def test_agent_only_accepts_a_language_agnostic_repo_name(self):
        project = self.generate(
            "templates/agent-only", project_name="Quick Try", repo_name="quick-try"
        )

        self.assertEqual(
            {
                path.relative_to(project).as_posix()
                for path in project.rglob("*")
                if path.is_file()
            },
            {"README.md", "AGENTS.md", "CONTEXT.md", "tasks/lessons.md"},
        )
        self.assertIn("# Quick Try", (project / "README.md").read_text())
        config = json.loads(
            (REPOSITORY / "templates/agent-only/cookiecutter.json").read_text()
        )
        self.assertEqual(set(config), {"project_name", "repo_name", "description"})

    def test_interactive_selector_reaches_agent_only_without_ds_prompts(self):
        config_file = self.temporary_root / "cookiecutter.yaml"
        config_file.write_text(yaml.safe_dump(self.config))

        result = CliRunner().invoke(
            main,
            [
                str(REPOSITORY),
                "--config-file",
                str(config_file),
                "--output-dir",
                str(self.temporary_root / "output"),
            ],
            input="2\nQuick Try\nquick-try\nA small experiment.\n",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue((self.temporary_root / "output/quick-try/AGENTS.md").is_file())
        self.assertNotIn("package_name", result.output)
        self.assertNotIn("minimum_python_version", result.output)
        self.assertNotIn("blob_project_url", result.output)

    def test_blob_location_is_saved_in_project_configuration(self):
        url = "https://team.blob.core.windows.net/shared/projects/example"
        project = self.generate("templates/data-science", blob_project_url=url)

        self.assertEqual(
            yaml.safe_load((project / "conf/storage.yaml").read_text()),
            {"blob_project_url": url},
        )

    def test_blob_commands_use_configured_paths_and_skip_existing_files(self):
        url = "https://team.blob.core.windows.net/shared/projects/example"
        project = self.generate("templates/data-science", blob_project_url=url)
        script = runpy.run_path(str(project / "scripts/blob.py"))
        source = project / "data/04_model_output/a report.csv"
        source.write_text("result")
        cases = (
            (["list"], ["azcopy", "list", url]),
            (
                ["pull"],
                ["azcopy", "copy", f"{url}/raw", str(project / "data/01_raw")],
            ),
            (
                [
                    "pull",
                    "--source",
                    "processed/a table/v1.csv",
                    "--dest",
                    "data/03_model_input/a table.csv",
                ],
                [
                    "azcopy",
                    "copy",
                    f"{url}/processed/a%20table/v1.csv",
                    str(project / "data/03_model_input/a table.csv"),
                ],
            ),
            (
                [
                    "push",
                    "--source",
                    "data/04_model_output/a report.csv",
                    "--dest",
                    "outputs/run-001/a report.csv",
                ],
                [
                    "azcopy",
                    "copy",
                    str(source),
                    f"{url}/outputs/run-001/a%20report.csv",
                ],
            ),
        )
        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                with patch.dict(os.environ, SOURCE="", DEST=""), patch(
                    "subprocess.run"
                ) as run:
                    run.return_value.stdout = json.dumps(
                        {"tenantId": "test-tenant", "user": {"type": "user"}}
                    )
                    script["main"](arguments)
                self.assertEqual(
                    run.call_args_list[0].args[0],
                    ["az", "account", "show", "--output", "json"],
                )
                copy = run.call_args_list[1]
                if arguments[0] != "list":
                    expected += [
                        "--recursive=true",
                        "--as-subdir=false",
                        "--overwrite=false",
                    ]
                self.assertEqual(copy.args[0], expected)
                self.assertEqual(copy.kwargs["cwd"], project)
                self.assertTrue(copy.kwargs["check"])
                self.assertEqual(copy.kwargs["env"]["AZCOPY_AUTO_LOGIN_TYPE"], "AZCLI")
                self.assertEqual(copy.kwargs["env"]["AZCOPY_TENANT_ID"], "test-tenant")

    def test_blob_helper_uses_the_selected_managed_identity_without_a_tenant(self):
        project = self.generate(
            "templates/data-science",
            blob_project_url="https://team.blob.core.windows.net/project",
        )
        script = runpy.run_path(str(project / "scripts/blob.py"))
        identities = (
            ({"name": "systemAssignedIdentity"}, None, None),
            (
                {
                    "name": "userAssignedIdentity",
                    "assignedIdentityInfo": "MSIClient-selected-client-id",
                },
                "AZCOPY_MSI_CLIENT_ID",
                "selected-client-id",
            ),
            (
                {
                    "name": "userAssignedIdentity",
                    "assignedIdentityInfo": "MSIResource-/subscriptions/example/identity",
                },
                "AZCOPY_MSI_RESOURCE_STRING",
                "/subscriptions/example/identity",
            ),
        )
        stale_settings = {
            "SOURCE": "",
            "DEST": "",
            "AZCOPY_TENANT_ID": "stale-tenant",
            "AZCOPY_MSI_CLIENT_ID": "stale-client",
            "AZCOPY_MSI_OBJECT_ID": "stale-object",
            "AZCOPY_MSI_RESOURCE_STRING": "stale-resource",
        }
        for identity, selector, value in identities:
            with self.subTest(identity=identity):
                with patch.dict(os.environ, stale_settings), patch(
                    "subprocess.run"
                ) as run:
                    run.return_value.stdout = json.dumps(
                        {"tenantId": "test-tenant", "user": identity}
                    )
                    script["main"](["list"])
                environment = run.call_args.kwargs["env"]
                self.assertEqual(environment["AZCOPY_AUTO_LOGIN_TYPE"], "MSI")
                self.assertNotIn("AZCOPY_TENANT_ID", environment)
                for setting in stale_settings:
                    if setting.startswith("AZCOPY_MSI_"):
                        if setting == selector:
                            self.assertEqual(environment[setting], value)
                        else:
                            self.assertNotIn(setting, environment)

        with patch.dict(os.environ, SOURCE="", DEST=""), patch("subprocess.run") as run:
            run.return_value.stdout = json.dumps(
                {
                    "user": {
                        "name": "userAssignedIdentity",
                        "assignedIdentityInfo": "unknown",
                    }
                }
            )
            with self.assertRaisesRegex(ValueError, "client ID"):
                script["main"](["list"])
            self.assertEqual(run.call_count, 1)

    def test_blob_helper_refuses_missing_config_or_paths_outside_the_project_prefix(
        self,
    ):
        project = self.generate("templates/data-science")
        script = runpy.run_path(str(project / "scripts/blob.py"))
        config = project / "conf/storage.yaml"
        with patch("subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "Set blob_project_url"):
                script["main"](["list"])
            run.assert_not_called()

        url = "https://team.blob.core.windows.net/shared/projects/example"
        config.write_text(yaml.safe_dump({"blob_project_url": url}))
        for source in (
            "../other-project",
            "/raw",
            "raw/../other-project",
            "https://other.blob.core.windows.net/container",
            "raw/*",
            "raw/file?sig=secret",
        ):
            with self.subTest(source=source), patch("subprocess.run") as run:
                with self.assertRaisesRegex(ValueError, "relative Blob path"):
                    script["main"](["pull", "--source", source, "--dest", "data/input"])
                run.assert_not_called()

        with patch.dict(os.environ, SOURCE="", DEST=""), patch("subprocess.run") as run:
            with self.assertRaises(SystemExit):
                script["main"](["push"])
            with self.assertRaises(subprocess.CalledProcessError):
                run.side_effect = subprocess.CalledProcessError(
                    1, ["az", "account", "show"]
                )
                script["main"](["pull"])
            self.assertEqual(run.call_count, 1)

    def test_make_data_commands_pass_paths_without_shell_interpolation(self):
        project = self.generate("templates/data-science")
        tools = self.temporary_root / "bin"
        tools.mkdir()
        uv = tools / "uv"
        uv.write_text(
            f"#!{sys.executable}\n"
            "import json, os, pathlib, sys\n"
            "pathlib.Path('invocation.json').write_text(json.dumps({\n"
            "    'arguments': sys.argv[1:],\n"
            "    'source': os.environ.get('SOURCE'),\n"
            "    'dest': os.environ.get('DEST'),\n"
            "}))\n"
        )
        uv.chmod(0o755)
        source = "data/a file'; touch should-not-exist; echo 'readings.csv"
        destination = "outputs/run $1/readings.csv"
        for action in ("list", "pull", "push"):
            with self.subTest(action=action):
                subprocess.run(
                    [
                        "make",
                        f"data-{action}",
                        f"SOURCE={source}",
                        f"DEST={destination}",
                    ],
                    cwd=project,
                    env=dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}"),
                    check=True,
                    capture_output=True,
                )
                invocation = json.loads((project / "invocation.json").read_text())
                self.assertEqual(
                    invocation["arguments"],
                    ["run", "--locked", "python", "scripts/blob.py", action],
                )
                self.assertEqual(invocation["source"], source)
                if action != "list":
                    self.assertEqual(invocation["dest"], destination)
                self.assertFalse((project / "should-not-exist").exists())

    def test_blob_urls_with_credentials_or_invalid_locations_fail(self):
        invalid_urls = (
            "https://team.blob.core.windows.net/shared/project?sig=secret",
            "https://user:secret@team.blob.core.windows.net/shared/project",
            "http://team.blob.core.windows.net/shared/project",
            "https://team.blob.core.windows.net",
            "https://team.blob.core.windows.net/shared/project#fragment",
        )
        for url in invalid_urls:
            with self.subTest(url=url), self.assertRaises(FailedHookException):
                self.generate("templates/data-science", blob_project_url=url)

    def test_hyphenated_repo_derives_a_python_package_name(self):
        project = self.generate("templates/data-science", repo_name="energy-analysis")

        self.assertTrue((project / "src/energy_analysis").is_dir())
        self.assert_rendered_python(project)

    def test_python_version_is_consistent_across_project_and_containers(self):
        for version in ("3.14", "3.13"):
            with self.subTest(version=version):
                project = self.generate(
                    "templates/data-science",
                    minimum_python_version=version,
                    include_streamlit_app="yes",
                    include_fastapi_app="yes",
                )
                self.assertEqual(
                    (project / ".python-version").read_text().strip(), version
                )
                self.assertIn(
                    f'requires-python = ">={version}"',
                    (project / "pyproject.toml").read_text(),
                )
                for name in (
                    "Dockerfile",
                    "app_streamlit/Dockerfile",
                    "app_fastapi/Dockerfile",
                ):
                    self.assertIn(
                        f"FROM python:{version}-slim",
                        (project / name).read_text(),
                    )

    def test_invalid_python_package_names_fail(self):
        for package_name in (
            "with-hyphens",
            "class",
            "123example",
            'bad"name',
            "_analysis",
            "analysis_",
            "_",
        ):
            with self.subTest(name=package_name), self.assertRaises(
                FailedHookException
            ):
                self.generate("templates/data-science", package_name=package_name)

    def test_default_make_prints_help_without_initialising_a_project(self):
        project = self.generate("templates/data-science")

        result = subprocess.run(
            ["make"], cwd=project, check=True, capture_output=True, text=True
        )

        self.assertIn("setup", result.stdout)
        self.assertIn("check", result.stdout)
        self.assertFalse((project / ".git").exists())
        self.assertFalse((project / ".venv").exists())

    def test_clean_removes_caches_and_preserves_project_data(self):
        project = self.generate("templates/data-science")
        preview = subprocess.run(
            ["make", "--dry-run", "clean"],
            cwd=project,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertNotIn("docker", preview.stdout)
        for name in ("data/01_raw/keep.txt", "models/keep.bin"):
            (project / name).write_text("keep this file")
        for name in (".pytest_cache", ".ruff_cache", "build", "dist"):
            (project / name).mkdir()
            (project / name / "temporary.txt").write_text("cache")

        subprocess.run(["make", "clean"], cwd=project, check=True, capture_output=True)

        for name in ("data/01_raw/keep.txt", "models/keep.bin"):
            self.assertEqual((project / name).read_text(), "keep this file")
        for name in (".pytest_cache", ".ruff_cache", "build", "dist"):
            self.assertFalse((project / name).exists())

    def test_container_stop_commands_address_only_the_named_project_container(self):
        project = self.generate(
            "templates/data-science",
            include_fastapi_app="yes",
            include_streamlit_app="yes",
        )
        for command, image in (("kill-fastapi", "api"), ("kill-streamlit", "webapp")):
            with self.subTest(command=command):
                result = subprocess.run(
                    ["make", "--dry-run", command],
                    cwd=project,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    result.stdout.strip(), f"docker stop {project.name}_{image}"
                )

    def test_github_workflow_expressions_survive_generation_without_agents(self):
        project = self.generate(
            "templates/data-science", include_agent_scaffolding="no"
        )
        source = (
            REPOSITORY
            / "templates/data-science/{{ cookiecutter.repo_name }}"
            / ".github/workflows/checks.yml"
        )
        generated = (project / ".github/workflows/checks.yml").read_text()

        self.assertEqual(generated, source.read_text())
        self.assertIn("${{ github.ref }}", generated)
        workflow = yaml.load(generated, Loader=yaml.BaseLoader)
        self.assertEqual(workflow["on"]["pull_request"]["branches"], ["main", "dev"])
        self.assertTrue((project / ".github/ISSUE_TEMPLATE/work.yml").is_file())

    def test_label_setup_uses_the_same_vocabulary_on_repeated_runs(self):
        project = self.generate("templates/data-science")
        labels = json.loads((project / ".github/labels.json").read_text())
        script = runpy.run_path(str(project / "scripts/setup_github_labels.py"))

        with patch("subprocess.run") as run:
            script["main"]()
            script["main"]()

        self.assertEqual(run.call_count, len(labels) * 2)
        self.assertEqual(
            run.call_args_list[: len(labels)], run.call_args_list[len(labels) :]
        )
        for call, label in zip(run.call_args_list, labels):
            self.assertEqual(call.args[0][:4], ["gh", "label", "create", label["name"]])
            self.assertIn("--force", call.args[0])
            self.assertEqual(call.kwargs["cwd"], project)
            self.assertTrue(call.kwargs["check"])

    def test_container_template_stays_inactive_with_and_without_apps(self):
        for apps in ("no", "yes"):
            with self.subTest(apps=apps):
                project = self.generate(
                    "templates/data-science",
                    include_agent_scaffolding="no",
                    include_streamlit_app=apps,
                    include_fastapi_app=apps,
                )
                self.assertEqual(
                    sorted(p.name for p in (project / ".github/workflows").iterdir()),
                    ["checks.yml"],
                )
                source = (
                    REPOSITORY
                    / "templates/data-science/{{ cookiecutter.repo_name }}"
                    / ".github/workflow-templates/build-containers.yml"
                )
                generated = project / ".github/workflow-templates/build-containers.yml"
                self.assertEqual(generated.read_bytes(), source.read_bytes())
                self.assertTrue((project / "docs/deployments.md").is_file())
                self.assertIn(
                    "docs/deployments.md", (project / "README.md").read_text()
                )

    def test_container_publishing_requires_validation_and_main(self):
        project = self.generate("templates/data-science")
        workflow = yaml.load(
            (project / ".github/workflow-templates/build-containers.yml").read_text(),
            Loader=yaml.BaseLoader,
        )
        self.assertEqual(
            set(workflow["on"]), {"pull_request", "push", "workflow_dispatch"}
        )
        self.assertEqual(workflow["on"]["push"]["branches"], ["main"])
        self.assertEqual(workflow["on"]["pull_request"]["branches"], ["main"])
        containers = workflow["jobs"]["containers"]
        self.assertEqual(containers["needs"], "validate")
        self.assertEqual(
            containers["env"]["PUBLISH_ALLOWED"],
            "${{ github.ref == 'refs/heads/main' && "
            "(github.event_name == 'push' || github.event_name == 'workflow_dispatch') }}",
        )
        steps = containers["steps"]
        login = next(
            step for step in steps if "docker/login-action@" in step.get("uses", "")
        )
        self.assertEqual(login["if"], "env.PUBLISH_ALLOWED == 'true'")
        build = next(step for step in steps if step.get("id") == "image")
        self.assertEqual(build["with"]["push"], "${{ env.PUBLISH_ALLOWED == 'true' }}")

        credentials = next(
            step
            for step in steps
            if step.get("name") == "Check registry secret configuration"
        )
        for username, password, success in (
            ("", "", False),
            ("test-user", "", False),
            ("", "test-password", False),
            ("test-user", "test-password", True),
        ):
            result = subprocess.run(
                ["bash", "-eu", "-c", credentials["run"]],
                env=dict(os.environ, ACR_USERNAME=username, ACR_PASSWORD=password),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode == 0, success)

    def test_ci_summary_counts_failures_errors_and_skips(self):
        project = self.generate("templates/data-science")
        workflow = yaml.safe_load(
            (project / ".github/workflows/checks.yml").read_text()
        )
        summary_step = next(
            step
            for step in workflow["jobs"]["checks"]["steps"]
            if step.get("name") == "Summarise tests"
        )
        reports = project / "test-results"
        reports.mkdir()
        (reports / "junit.xml").write_text(
            "<testsuites><testsuite>"
            '<testcase classname="suite" name="passed" />'
            '<testcase classname="suite" name="failed"><failure /></testcase>'
            '<testcase classname="suite" name="error"><error /></testcase>'
            '<testcase classname="suite" name="skipped"><skipped /></testcase>'
            "</testsuite></testsuites>"
        )
        summary = project / "summary.md"
        environment = dict(os.environ, GITHUB_STEP_SUMMARY=str(summary))
        subprocess.run(
            ["bash", "-c", summary_step["run"]],
            cwd=project,
            env=environment,
            check=True,
        )
        output = summary.read_text()
        self.assertIn("| 1 | 2 | 1 | 4 |", output)
        self.assertIn("suite.failed", output)
        self.assertIn("suite.error", output)

        (reports / "junit.xml").unlink()
        summary.unlink()
        subprocess.run(
            ["bash", "-c", summary_step["run"]],
            cwd=project,
            env=environment,
            check=True,
        )
        self.assertIn("Pytest produced no report", summary.read_text())

    def test_reference_examples_can_be_added_without_agent_scaffolding(self):
        project = self.generate(
            "templates/data-science",
            include_agent_scaffolding="no",
            include_reference_examples="yes",
        )

        self.assertTrue((project / "examples/blob/readings.csv").is_file())
        self.assertTrue((project / "examples/fabric/query_gold.py").is_file())
        self.assertTrue((project / "examples/models/train.py").is_file())
        self.assertTrue((project / "examples/mlflow/track_training.py").is_file())
        self.assertTrue((project / "examples/posthog/product_analytics.py").is_file())
        self.assertTrue((project / "examples/posthog/streamlit_app.py").is_file())
        self.assertTrue((project / "examples/posthog/api.py").is_file())
        self.assertTrue((project / "examples/posthog/.env.example").is_file())
        self.assertIn("## Reference examples", (project / "README.md").read_text())
        self.assertNotIn("mssql-python", (project / "pyproject.toml").read_text())
        self.assertNotIn("scikit-learn", (project / "pyproject.toml").read_text())
        self.assertNotIn("mlflow", (project / "pyproject.toml").read_text())
        self.assertNotIn("posthog", (project / "pyproject.toml").read_text())
        self.assert_rendered_python(project)

    def test_apps_and_metadata_preserve_unicode_and_escapes(self):
        title = 'An "Example" 📈 Project'
        description = "First line\nSecond \\ line 😀\t\x7f"
        author = 'Zoë "Z" 🛰'
        project = self.generate(
            "templates/data-science",
            repo_name="analysis-📈",
            package_name="energy_analysis",
            project_name=title,
            description=description,
            author_name=author,
            include_reference_examples="yes",
            include_streamlit_app="yes",
            include_fastapi_app="yes",
        )
        self.assert_rendered_python(project)
        metadata = tomllib.loads((project / "pyproject.toml").read_text())["project"]
        self.assertEqual(metadata["description"], description)
        self.assertEqual(metadata["authors"], [{"name": author}])
        tracking = yaml.safe_load(
            (project / "examples/mlflow/tracking.yaml").read_text()
        )
        self.assertEqual(tracking["experiment_name"], project.name)
        for path in (
            "app_fastapi/main.py",
            "app_streamlit/app.py",
            "examples/posthog/api.py",
            "examples/posthog/streamlit_app.py",
        ):
            with self.subTest(path=path):
                tree = ast.parse((project / path).read_text())
                literals = [
                    node.value
                    for node in ast.walk(tree)
                    if isinstance(node, ast.Constant)
                ]
                self.assertIn(title, literals)
                if path.startswith("examples/"):
                    self.assertIn(project.name, literals)

    def test_generated_posthog_helper_matches_reviewed_template_version(self):
        project = self.generate(
            "templates/data-science", include_reference_examples="yes"
        )
        source = (project / "examples/posthog/product_analytics.py").read_bytes()
        git_blob = b"blob " + str(len(source)).encode() + b"\0" + source
        self.assertEqual(
            hashlib.sha1(git_blob).hexdigest(),
            "d00b91cba504d5c1fa46b2cbaac1a95ade46f369",
        )

    def test_project_data_guide_is_self_contained_with_agent_scaffolding_disabled(self):
        project = self.generate(
            "templates/data-science",
            include_agent_scaffolding="no",
            include_reference_examples="yes",
        )
        markdown = "\n".join(path.read_text() for path in project.rglob("*.md"))
        self.assertNotIn("github.com/HoareLea/data_team_projects", markdown)
        self.assertTrue((project / "docs/data.md").is_file())
        self.assertTrue((project / "docs/models.md").is_file())
        self.assertIn("docs/data.md", (project / "README.md").read_text())
        for name in ("project_workflow.md", "data_on_vm.md"):
            self.assertNotIn(f"ds-project-template/blob/main/docs/{name}", markdown)
        for path in project.rglob("*.md"):
            for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text()):
                target = urlsplit(link.strip("<>"))
                if not target.scheme and target.path:
                    self.assertTrue(
                        (path.parent / unquote(target.path)).exists(),
                        f"Broken link in {path.relative_to(project)}: {link}",
                    )
        for path in (
            REPOSITORY / "README.md",
            project / "README.md",
        ):
            content = path.read_text()
            self.assertIn("https://tetratechincuk.sharepoint.com/", content)
            self.assertIn("Data%20Team%20Projects", content)
            self.assertNotIn("github.com/HoareLea/data_team_projects", content)

    def test_blob_example_sums_energy_and_preserves_existing_output(self):
        project = self.generate(
            "templates/data-science", include_reference_examples="yes"
        )
        source = project / "examples/blob/readings.csv"
        original_source = source.read_bytes()
        output = project / "data/04_model_output/demo/total.csv"
        command = [
            sys.executable,
            str(project / "examples/blob/process_readings.py"),
            str(source),
            str(output),
        ]
        subprocess.run(command, cwd=project, check=True, capture_output=True)
        with output.open(newline="") as contents:
            self.assertEqual(
                list(csv.DictReader(contents)), [{"total_energy_kwh": "6.0"}]
            )

        original_output = output.read_bytes()
        repeated = subprocess.run(
            command, cwd=project, capture_output=True, check=False
        )
        self.assertNotEqual(repeated.returncode, 0)
        self.assertEqual(output.read_bytes(), original_output)
        self.assertEqual(source.read_bytes(), original_source)

    def test_blob_example_rejects_invalid_inputs_before_writing(self):
        project = self.generate(
            "templates/data-science", include_reference_examples="yes"
        )
        invalid_inputs = (
            "timestamp_utc,energy_kwh\n2026-01-01T00:00:00,1.0\n",
            "timestamp_utc,energy_kwh\n2026-01-01T00:00:00+00:00,NaN\n",
            "timestamp_utc,energy_kwh\n2026-01-01T00:00:00+00:00,-1\n",
            "timestamp_utc,energy_kwh\n",
        )
        for index, contents in enumerate(invalid_inputs):
            with self.subTest(index=index):
                source = project / f"invalid-{index}.csv"
                source.write_text(contents)
                output = project / f"output-{index}.csv"
                result = subprocess.run(
                    [
                        sys.executable,
                        str(project / "examples/blob/process_readings.py"),
                        str(source),
                        str(output),
                    ],
                    cwd=project,
                    capture_output=True,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
