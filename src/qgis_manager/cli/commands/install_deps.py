"""Install-deps command implementation."""

import argparse

from ...dependencies import DependencyPolicy, install_external_libs
from .. import console
from ..base import BaseCommand


class InstallDepsCommand(BaseCommand):
    """Command to install plugin dependencies to a local folder."""

    examples = (
        "    # Install dependencies into the default 'libs' folder\n"
        "    qgis-manage install-deps\n\n"
        "    # Install into a custom target folder\n"
        "    qgis-manage install-deps --target vendor\n"
    )

    @property
    def name(self) -> str:
        """Return the command name.

        Returns:
            Command name.
        """
        return "install-deps"

    @property
    def help(self) -> str:
        """Return the command help text.

        Returns:
            Help text.
        """
        return "Install plugin dependencies to a local folder"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments.

        Args:
            parser: Command parser.
        """
        parser.add_argument("--path", default=".", help="Project root directory")
        parser.add_argument(
            "--target", default="libs", help="Target directory for libraries"
        )
        parser.add_argument(
            "--timeout",
            type=int,
            default=300,
            help="Maximum seconds for the dependency installer",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print the installer command without running it",
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code.
        """
        root = self.project_root(args)
        policy = DependencyPolicy(timeout=args.timeout, dry_run=args.dry_run)
        if install_external_libs(root, args.target, policy=policy):
            console.echo("✨ Dependencies ready.")
            return 0
        else:
            return 1
