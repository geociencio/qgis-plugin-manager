"""Remove deployed plugin command implementation."""

import argparse

from ...config import load_config, load_project_config
from ...core import uninstall_plugin
from .. import console
from ..base import BaseCommand


class DCleanCommand(BaseCommand):
    """Command to remove the deployed plugin from a QGIS profile."""

    examples = (
        "    # Remove the plugin from the default QGIS profile\n"
        "    qgis-manage dclean\n\n"
        "    # Remove from a QGIS 4 profile without confirmation\n"
        "    qgis-manage dclean --qgis-version 4 --yes\n"
    )

    @property
    def name(self) -> str:
        """Return the command name.

        Returns:
            Command name.
        """
        return "dclean"

    @property
    def help(self) -> str:
        """Return the command help text.

        Returns:
            Help text.
        """
        return "Remove the deployed plugin from the QGIS profile"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments.

        Args:
            parser: Command parser.
        """
        self.add_common_args(parser)
        parser.add_argument(
            "--qgis-version",
            type=int,
            help="Major QGIS version (3 or 4)",
        )
        parser.add_argument(
            "--yes",
            "-y",
            action="store_true",
            help="Remove without asking for confirmation",
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code.
        """
        root = self.project_root(args)

        settings = load_config()
        settings = load_project_config(root, settings)

        target_profile = args.profile or settings.profile
        qgis_version = args.qgis_version or settings.qgis_version

        if not args.yes and not console.confirm(
            f"🗑️  Remove the deployed plugin from profile "
            f"'{target_profile}' (QGIS {qgis_version})?"
        ):
            console.echo("Aborted.")
            return 0

        removed = uninstall_plugin(
            root, profile=target_profile, qgis_version=qgis_version
        )

        if removed:
            console.echo(console.style(f"🗑️  Removed {removed}", fg="green"))
        else:
            console.echo("Plugin not deployed. Nothing to remove.")
        return 0
