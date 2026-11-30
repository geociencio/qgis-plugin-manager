"""Init command implementation."""

import argparse
from pathlib import Path

from ...core import init_plugin_project
from .. import console
from ..base import BaseCommand


class InitCommand(BaseCommand):
    """Command to initialize a new QGIS plugin project scaffolding."""

    examples = (
        "    # Create a processing plugin\n"
        '    qgis-manage init "My Plugin" --author "Tester" '
        '--email "test@test.com" --template processing\n'
    )

    @property
    def name(self) -> str:
        """Return the command name.

        Returns:
            Command name.
        """
        return "init"

    @property
    def help(self) -> str:
        """Return the command help text.

        Returns:
            Help text.
        """
        return "Initialize a new QGIS plugin project scaffolding"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments.

        Args:
            parser: Command parser.
        """
        parser.add_argument("name", help="Name of the plugin")
        parser.add_argument(
            "--path",
            default=".",
            help="Directory where the project folder will be created",
        )
        parser.add_argument("--author", help="Author of the plugin")
        parser.add_argument("--email", help="Author email")
        parser.add_argument(
            "--description", default="A QGIS plugin.", help="Plugin description"
        )
        parser.add_argument(
            "--template",
            default="default",
            help="Project template (default, processing, dockwidget)",
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code.
        """
        author = args.author
        if not author:
            author = console.prompt("Author name")

        email = args.email
        if not email:
            email = console.prompt("Author email")

        init_plugin_project(
            Path(args.path),
            args.name,
            author,
            email,
            args.description,
            args.template,
        )
        msg = console.style(
            f"✅ Plugin '{args.name}' initialized successfully.",
            fg="green",
            bold=True,
        )
        console.echo(msg)
        return 0
