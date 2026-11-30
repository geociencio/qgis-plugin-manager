"""Configuration loading for user and project settings."""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .toml_utils import load_toml


@dataclass
class Settings:
    """Store application settings."""

    profile: str = "default"
    qgis_version: int = 3
    backup: bool = True
    max_backups: int = 3
    auto_compile: bool = True
    hooks: dict[str, str] = field(default_factory=dict)
    docs_entry: str = "help/html/index.html"
    max_package_size_mb: float = 25.0
    icon_min_px: int = 32
    normalize_permissions: bool = False


def config_path() -> Path:
    """Return the user config path following XDG/APPDATA conventions.

    Returns:
        Path to ``config.toml`` for the current user.
    """
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "qgis-manager" / "config.toml"


def load_config() -> Settings:
    """Load configuration from the user config path.

    Returns:
        Parsed application settings, with defaults for missing values.
    """
    settings = Settings()

    path = config_path()
    if path.exists():
        data = load_toml(path)
        defaults = data.get("defaults", {})
        settings.profile = defaults.get("profile", settings.profile)
        settings.qgis_version = defaults.get("qgis_version", settings.qgis_version)
        settings.backup = defaults.get("backup", settings.backup)
        settings.max_backups = defaults.get("max_backups", settings.max_backups)
        settings.auto_compile = defaults.get("auto_compile", settings.auto_compile)
        settings.docs_entry = defaults.get("docs_entry", settings.docs_entry)
        settings.max_package_size_mb = defaults.get(
            "max_package_size_mb", settings.max_package_size_mb
        )
        settings.icon_min_px = defaults.get("icon_min_px", settings.icon_min_px)
        settings.normalize_permissions = defaults.get(
            "normalize_permissions", settings.normalize_permissions
        )

    return settings


def load_project_config(project_root: Path, base_settings: Settings) -> Settings:
    """Load project-specific overrides from pyproject.toml.

    Args:
        project_root: Project root containing pyproject.toml.
        base_settings: User settings to override.

    Returns:
        The updated settings object.
    """
    pyproject_path = project_root / "pyproject.toml"
    if pyproject_path.exists():
        data = load_toml(pyproject_path)
        tool_config = data.get("tool", {}).get("qgis-manager", {})

        # Overrides from pyproject.toml
        base_settings.profile = tool_config.get("profile", base_settings.profile)
        base_settings.qgis_version = tool_config.get(
            "qgis_version", base_settings.qgis_version
        )
        base_settings.backup = tool_config.get("backup", base_settings.backup)
        base_settings.max_backups = tool_config.get(
            "max_backups", base_settings.max_backups
        )
        base_settings.auto_compile = tool_config.get(
            "auto_compile", base_settings.auto_compile
        )
        base_settings.hooks = tool_config.get("hooks", base_settings.hooks)
        base_settings.docs_entry = tool_config.get(
            "docs_entry", base_settings.docs_entry
        )
        base_settings.max_package_size_mb = tool_config.get(
            "max_package_size_mb", base_settings.max_package_size_mb
        )
        base_settings.icon_min_px = tool_config.get(
            "icon_min_px", base_settings.icon_min_px
        )
        base_settings.normalize_permissions = tool_config.get(
            "normalize_permissions", base_settings.normalize_permissions
        )

    return base_settings
