"""Tests for the docs validate command."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from .command_test_base import _CommandTestBase


class TestDocsCommand(_CommandTestBase):
    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer_output")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_json_envelope(self, mock_find, mock_run):
        root = Path("/tmp/project")
        analyzer = {"schema": "qgis-analyzer-docs", "summary": {"errors": 0}}
        mock_find.return_value = root
        mock_run.return_value = (0, json.dumps(analyzer))

        exit_code, output, _ = self._invoke(["docs", "validate", str(root), "--json"])

        self.assertEqual(exit_code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["command"], "docs")
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["analyzer"], analyzer)

    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer_output")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_json_invalid_output(self, mock_find, mock_run):
        mock_find.return_value = Path("/tmp/project")
        mock_run.return_value = (0, "not json")

        exit_code, _, error = self._invoke(["docs", "validate", "--json"])

        self.assertEqual(exit_code, 2)
        self.assertIn("invalid JSON", error)

    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_human_failure(self, mock_find, mock_run):
        mock_find.return_value = Path("/tmp/project")
        mock_run.return_value = 1

        exit_code, output, _ = self._invoke(["docs", "validate"])

        self.assertEqual(exit_code, 1)
        self.assertIn("Docstring validation failed", output)

    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer_output")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_passes_analyzer_flags(self, mock_find, mock_run):
        root = Path("/tmp/project")
        mock_find.return_value = root
        mock_run.return_value = (0, '{"schema": "qgis-analyzer-docs"}')

        exit_code, _, _ = self._invoke(
            [
                "docs",
                "validate",
                str(root),
                "--style",
                "google",
                "--strict",
                "--include-private",
                "--skip-short-docstrings",
                "--exclude",
                "tests",
                "--exclude",
                "docs",
                "--json",
            ]
        )

        self.assertEqual(exit_code, 0)
        call_args = mock_run.call_args.args
        self.assertEqual(call_args[0], root.resolve())
        self.assertEqual(call_args[1:3], ("docs", "validate"))
        self.assertIn("--style", call_args)
        self.assertIn("google", call_args)
        self.assertIn("--strict", call_args)
        self.assertIn("--include-private", call_args)
        self.assertIn("--skip-short-docstrings", call_args)
        self.assertEqual(call_args.count("--exclude"), 2)

    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer_output")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_json_empty_output(self, mock_find, mock_run):
        mock_find.return_value = Path("/tmp/project")
        mock_run.return_value = (0, "")

        exit_code, _, error = self._invoke(["docs", "validate", "--json"])

        self.assertEqual(exit_code, 2)
        self.assertIn("no JSON payload", error)

    @patch("qgis_manager.cli.commands.docs.run_qgis_analyzer")
    @patch("qgis_manager.cli.base.find_project_root")
    def test_docs_human_success(self, mock_find, mock_run):
        mock_find.return_value = Path("/tmp/project")
        mock_run.return_value = 0

        exit_code, _, _ = self._invoke(["docs", "validate"])

        self.assertEqual(exit_code, 0)
