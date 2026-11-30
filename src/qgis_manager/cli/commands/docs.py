"""Docstring validation command implementation."""

import argparse
import json
from pathlib import Path

from .. import console
from ..analyzer import run_qgis_analyzer, run_qgis_analyzer_output
from ..base import BaseCommand
from ..json_output import emit_json


class DocsCommand(BaseCommand):
    """Validate Args/Returns/Raises structure through qgis-plugin-analyzer."""

    examples = (
        "    # Validate docstrings in the current project\n"
        "    qgis-manage docs validate\n\n"
        "    # Fail on findings in CI\n"
        "    qgis-manage docs validate --strict --json\n"
    )

    @property
    def name(self) -> str:
        """Return the command name.

        Returns:
            Command name.
        """
        return "docs"

    @property
    def help(self) -> str:
        """Return the command help text.

        Returns:
            Help text.
        """
        return "Validate docstring structure (Args, Returns, Raises)"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments.

        Args:
            parser: Command parser.
        """
        subparsers = parser.add_subparsers(
            dest="subcommand", metavar="SUBCOMMAND", required=True
        )
        validate = subparsers.add_parser(
            "validate", help="Validate docstrings against signatures and bodies"
        )
        validate.add_argument(
            "path", nargs="?", default=".", help="Project directory (default: .)"
        )
        validate.add_argument(
            "--style",
            choices=["auto", "google", "numpy", "sphinx"],
            default="auto",
            help="Expected docstring style (default: auto)",
        )
        validate.add_argument(
            "--strict", action="store_true", help="Exit 1 when findings are reported"
        )
        validate.add_argument(
            "--include-private",
            action="store_true",
            help="Validate private functions and methods",
        )
        validate.add_argument(
            "--skip-short-docstrings",
            action="store_true",
            help="Skip docstrings that only contain a summary",
        )
        validate.add_argument(
            "--exclude",
            action="append",
            default=[],
            help="Additional analyzer ignore pattern (repeatable)",
        )
        validate.add_argument(
            "--json", action="store_true", help="Emit a machine-readable report"
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code.
        """
        if args.subcommand != "validate":
            console.echo("❌ Use 'docs validate'.", err=True)
            return 1
        root = Path(args.path).resolve()
        analyzer_args = self._analyzer_args(args)
        if args.json:
            return self._run_json(root, args, analyzer_args)
        code = run_qgis_analyzer(root, "docs", "validate", *analyzer_args)
        if code != 0:
            console.echo("❌ Docstring validation failed.")
        return code

    @staticmethod
    def _analyzer_args(args: argparse.Namespace) -> list[str]:
        analyzer_args = ["--style", args.style]
        if args.strict:
            analyzer_args.append("--strict")
        if args.include_private:
            analyzer_args.append("--include-private")
        if args.skip_short_docstrings:
            analyzer_args.append("--skip-short-docstrings")
        for pattern in args.exclude:
            analyzer_args += ["--exclude", pattern]
        return analyzer_args

    def _run_json(
        self,
        root: Path,
        args: argparse.Namespace,
        analyzer_args: list[str],
    ) -> int:
        code, output = run_qgis_analyzer_output(
            root, "docs", "validate", *analyzer_args, "--json"
        )
        payload = None
        if output.strip():
            try:
                payload = json.loads(output)
            except json.JSONDecodeError:
                console.echo("❌ Analyzer returned invalid JSON.", err=True)
                return 2
        if not isinstance(payload, dict):
            console.echo("❌ Analyzer returned no JSON payload.", err=True)
            return 2
        emit_json(
            "docs",
            code == 0,
            errors=[] if code == 0 else [f"docs exit code {code}"],
            data={"exit_code": code, "analyzer": payload},
        )
        return code
