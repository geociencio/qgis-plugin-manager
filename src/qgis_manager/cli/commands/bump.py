"""Bump command implementation."""

import argparse
import logging
import re
from pathlib import Path

from ...metadata import (
    get_plugin_metadata,
    save_plugin_metadata,
    sync_metadata_version,
)
from ...toml_utils import get_project_version, set_project_version
from .. import console
from ..base import BaseCommand

logger = logging.getLogger(__name__)


class BumpCommand(BaseCommand):
    """Command to automate project versioning.

    Handles major, minor, and patch bumps, as well as syncing version
    from pyproject.toml to metadata.txt.
    """

    examples = (
        "    # Bump the patch version\n"
        "    qgis-manage bump patch\n\n"
        "    # Sync metadata.txt from pyproject.toml\n"
        "    qgis-manage bump sync\n"
    )

    @property
    def name(self) -> str:
        """Command name as it appears in the CLI.

        Returns:
            Command name.
        """
        return "bump"

    @property
    def help(self) -> str:
        """Help text for the command.

        Returns:
            Help text.
        """
        return "Automate project versioning"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure subcommand and arguments.

        Args:
            parser: Argument parser to configure.
        """
        self.add_common_args(parser, include_profile=False)
        subparsers = parser.add_subparsers(
            dest="subcommand", metavar="SUBCOMMAND", help="Bump subcommand"
        )

        subparsers.add_parser("major", help="Bump major version (X.y.z -> X+1.0.0)")
        subparsers.add_parser("minor", help="Bump minor version (x.Y.z -> x.Y+1.0)")
        subparsers.add_parser("patch", help="Bump patch version (x.y.Z -> x.y.Z+1)")
        subparsers.add_parser(
            "sync", help="Sync metadata.txt with pyproject.toml version"
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the bump command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code (0 for success, 1 for failure).
        """
        root = self.project_root(args)

        if args.subcommand in ["major", "minor", "patch"]:
            return self._bump_version(root, args.subcommand)
        elif args.subcommand == "sync":
            return self._sync_versions(root)
        else:
            console.echo(
                console.style(
                    "❌ No subcommand specified. Use --help for usage.", fg="red"
                )
            )
            return 1

    def _bump_version(self, root: Path, part: str) -> int:
        """Bump a part of the semantic version.

        Args:
            root: Project root directory.
            part: Part of the version to bump (major, minor, or patch).

        Returns:
            Exit code.
        """
        current = self._get_version(root)
        if not current:
            logger.error(f"Could not determine current version in {root}")
            console.echo(
                console.style("❌ Could not determine current version.", fg="red")
            )
            return 1

        match = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?", current.strip())
        if match is None:
            logger.error(f"Invalid version format '{current}'")
            console.echo(
                console.style(f"❌ Invalid version format: {current}", fg="red")
            )
            return 1
        major = int(match.group(1))
        minor = int(match.group(2) or 0)
        patch = int(match.group(3) or 0)

        if part == "major":
            major += 1
            minor = 0
            patch = 0
        elif part == "minor":
            minor += 1
            patch = 0
        elif part == "patch":
            patch += 1

        new_version = f"{major}.{minor}.{patch}"
        console.echo(f"⬆️ Bumping {part}: {current} -> {new_version}")

        # Update all files
        updated = self._update_version_in_files(root, new_version)
        if updated:
            console.echo(
                console.style(f"✅ Version bumped to {new_version}", fg="green")
            )
            return 0
        else:
            logger.error(f"Failed to update version entries to {new_version}")
            console.echo(
                console.style("❌ Failed to update version in files.", fg="red")
            )
            return 1

    def _sync_versions(self, root: Path) -> int:
        """Sync version from pyproject.toml to metadata.txt.

        Args:
            root: Project root directory.

        Returns:
            Exit code.
        """
        version = get_project_version(root / "pyproject.toml")
        if not version:
            console.echo(
                console.style("❌ No version found in pyproject.toml", fg="red")
            )
            return 1

        console.echo(f"🔄 Syncing version {version} to metadata.txt...")
        synced = sync_metadata_version(root)
        if synced:
            console.echo(console.style("✅ metadata.txt updated.", fg="green"))
        else:
            console.echo("✅ Already in sync.")

        return 0

    def _get_version(self, root: Path) -> str | None:
        """Get version from pyproject.toml or metadata.txt.

        Args:
            root: Project root directory.

        Returns:
            Version string or None if not found.
        """
        v = get_project_version(root / "pyproject.toml")
        if v:
            return v
        metadata = get_plugin_metadata(root)
        return metadata.get("version")

    def _update_version_in_files(self, root: Path, version: str) -> bool:
        """Update version in all tracked files.

        Args:
            root: Project root directory.
            version: New version string to set.

        Returns:
            True if all updates succeeded.
        """
        success = True

        # 1. Update pyproject.toml
        pyproj = root / "pyproject.toml"
        if pyproj.exists():
            if set_project_version(pyproj, version):
                console.echo("  📝 Updated pyproject.toml")
            else:
                logger.warning("Could not find version entry in pyproject.toml")
                success = False

        # 2. Update metadata.txt
        try:
            metadata = get_plugin_metadata(root)
            metadata["version"] = version
            save_plugin_metadata(root, metadata)
            console.echo("  📝 Updated metadata.txt")
        except (OSError, ValueError) as e:
            logger.error(f"Error updating metadata.txt: {e}")
            console.echo(
                console.style(f"  ❌ Error updating metadata.txt: {e}", fg="red")
            )
            success = False

        return success
