"""Exercise both starters through Cookiecutter's normal generation entry points."""

import ast
import itertools
import json
import os
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
        self.assertFalse((project / "app_streamlit").exists())
        self.assertFalse((project / "app_fastapi").exists())
        self.assertFalse((project / "assets").exists())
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
                for name in ("AGENTS.md", "CONTEXT.md", "docs", "tasks"):
                    self.assertEqual((project / name).exists(), agents == "yes")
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
        for package_name in ("with-hyphens", "class", "123example", 'bad"name'):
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


if __name__ == "__main__":
    unittest.main()
