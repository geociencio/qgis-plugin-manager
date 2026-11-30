"""Package command implementation."""

import argparse
from pathlib import Path

from ...config import Settings, load_config, load_project_config
from ...core import PackageRequest, PackageWorkflow, create_plugin_package
from ...dependencies import get_dependencies, install_external_libs
from ...metadata import get_plugin_metadata, sync_metadata_version
from ...toml_utils import get_project_version
from ...validation.artifact import ArtifactError, validate_artifact
from .. import console
from ..base import BaseCommand
from ..json_output import emit_json


class PackageCommand(BaseCommand):
    """Command to create a distributable ZIP package."""

    examples = (
        "    # Create a ZIP package\n"
        "    qgis-manage package\n\n"
        "    # Package with strict compliance check and version sync\n"
        "    qgis-manage package --repo-check --sync-version\n\n"
        "    # Stamp git build info into the packaged metadata.txt\n"
        "    qgis-manage package --stamp\n"
    )

    @property
    def name(self) -> str:
        """Return the command name.

        Returns:
            Command name.
        """
        return "package"

    @property
    def help(self) -> str:
        """Return the command help text.

        Returns:
            Help text.
        """
        return "Create distributable ZIP package"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments.

        Args:
            parser: Command parser.
        """
        self.add_common_args(parser, include_profile=False)
        parser.add_argument("-o", "--output", help="Output directory for ZIP")
        parser.add_argument(
            "--dev", action="store_true", help="Include development files in package"
        )
        parser.add_argument(
            "--repo-check",
            action="store_true",
            help="Strictly validate official repository compliance before packaging",
        )
        parser.add_argument(
            "--sync-version",
            action="store_true",
            help="Sync metadata.txt version from pyproject.toml",
        )
        parser.add_argument(
            "--stamp",
            action="store_true",
            help="Inject build metadata (git SHA, datetime, experimental) "
            "into the packaged metadata.txt",
        )
        parser.add_argument(
            "--release-version",
            help="Override the version used for the ZIP name and stamping",
        )
        parser.add_argument(
            "--trust",
            action="store_true",
            help="Allow dependency installation from this project (trusted only)",
        )
        parser.add_argument(
            "--json",
            action="store_true",
            help="Emit machine-readable JSON on stdout",
        )
        parser.add_argument(
            "--require-docs",
            action="store_true",
            help="Fail packaging when help/html/index.html is missing",
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Exit code.
        """
        root = self.project_root(args)
        settings = load_project_config(root, load_config())
        self._sync_version(root, args)
        if not self._validate_release_version(root, args):
            return self._failure(args, "release version validation failed")
        if not self._require_docs(root, args, settings):
            return self._failure(args, "required documentation is missing")
        if not self._install_dependencies(root, args):
            return self._failure(args, "dependency installation failed")
        if not self._check_compliance(root, args):
            return self._failure(args, "package compliance failed")
        zip_path = self._build_package(root, args, settings)
        if args.repo_check and not self._audit_artifact(zip_path, settings):
            return self._failure(args, "artifact validation failed")
        if args.json:
            emit_json(
                "package",
                True,
                data={"zip": str(zip_path)},
            )
        else:
            console.echo(console.style(f"✅ Package created: {zip_path}", fg="green"))
        return 0

    @staticmethod
    def _failure(args: argparse.Namespace, message: str) -> int:
        if getattr(args, "json", False):
            emit_json("package", False, errors=[message])
        return 1

    def _sync_version(self, root: Path, args: argparse.Namespace) -> None:
        if not args.sync_version:
            return
        py_version = get_project_version(root / "pyproject.toml")
        if py_version:
            console.echo(f"🔄 Syncing version to {py_version}...")
            sync_metadata_version(root)

    def _validate_release_version(self, root: Path, args: argparse.Namespace) -> bool:
        if not args.release_version:
            return True
        current = get_plugin_metadata(root).get("version")
        if args.stamp or current == args.release_version:
            return True
        console.echo(
            console.style(
                f"❌ --release-version {args.release_version} does not match "
                f"metadata.txt ({current or 'missing'}); use --stamp or "
                "--sync-version.",
                fg="red",
                bold=True,
            ),
            err=True,
        )
        return False

    def _require_docs(
        self, root: Path, args: argparse.Namespace, settings: Settings
    ) -> bool:
        if not args.require_docs:
            return True
        entry = settings.docs_entry
        path = Path(entry)
        if path.is_absolute():
            found = path.is_file()
        elif any(char in entry for char in "*?["):
            found = any(root.glob(entry))
        else:
            found = (root / entry).is_file()
        if found:
            return True
        console.echo(
            console.style(
                f"❌ --require-docs: configured docs entry '{entry}' is missing.",
                fg="red",
                bold=True,
            ),
            err=True,
        )
        return False

    def _install_dependencies(self, root: Path, args: argparse.Namespace) -> bool:
        dependencies = get_dependencies(root)
        if dependencies and not args.trust:
            console.echo(
                console.style(
                    "❌ Project declares dependencies; re-run with --trust "
                    "to allow installation.",
                    fg="red",
                    bold=True,
                ),
                err=True,
            )
            return False
        if not install_external_libs(root):
            console.echo(
                console.style(
                    "❌ Dependency installation failed; aborting package.",
                    fg="red",
                    bold=True,
                ),
                err=True,
            )
            return False
        return True

    def _check_compliance(self, root: Path, args: argparse.Namespace) -> bool:
        if not args.repo_check:
            return True
        from ...metadata import get_plugin_metadata as fetch_metadata
        from ...validation import (
            validate_metadata,
            validate_official_compliance,
            validate_project_structure,
        )

        console.echo("🔍 Running official repository compliance check...")
        metadata = fetch_metadata(root)
        meta_res = validate_metadata(metadata)
        repo_res = validate_official_compliance(root, metadata)
        struct_res = validate_project_structure(root, metadata)
        if meta_res.is_valid and repo_res.is_valid and struct_res.is_valid:
            console.echo(console.style("✅ Compliance check passed!", fg="green"))
            return True
        console.echo(
            console.style("❌ Package compliance failed:", fg="red", bold=True)
        )
        for err in meta_res.errors + repo_res.errors + struct_res.errors:
            console.echo(f"  • {err}")
        return False

    def _audit_artifact(self, zip_path: Path, settings: Settings) -> bool:
        try:
            artifact = validate_artifact(
                zip_path,
                max_size_mb=settings.max_package_size_mb,
                icon_min_px=settings.icon_min_px,
            )
        except ArtifactError as exc:
            console.echo(f"❌ Built artifact is invalid: {exc}", err=True)
            return False
        for warning in artifact.warnings:
            console.echo(f"⚠️  {warning}", err=True)
        if artifact.is_valid:
            return True
        console.echo(
            console.style("❌ Built artifact failed checks:", fg="red"), err=True
        )
        for error in artifact.errors:
            console.echo(f"  • {error}", err=True)
        return False

    def _build_package(
        self, root: Path, args: argparse.Namespace, settings: Settings
    ) -> Path:
        request = PackageRequest(
            project_root=root,
            output_dir=Path(args.output) if args.output else None,
            include_dev=args.dev,
            stamp=args.stamp,
            release_version=args.release_version,
            normalize_permissions=args.repo_check or settings.normalize_permissions,
        )
        workflow = PackageWorkflow(package=create_plugin_package)
        if args.json:
            return workflow.create(request).zip_path
        with console.progressbar(
            length=100,
            label="📦 Packaging files",
            fill_char="#",
            empty_char="-",
            show_pos=True,
        ) as bar:

            def _update_bar(n: int) -> None:
                if bar.length == 100:
                    bar.length = n
                    bar.update(0)
                else:
                    bar.update(n)

            return workflow.create(request, callback=_update_bar).zip_path
