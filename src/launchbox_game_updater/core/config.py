import logging
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

from launchbox_game_updater.core.utils import read_toml
from launchbox_game_updater.models import FileConfig

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _load_file_config() -> FileConfig:
    """Read config.toml and coerce its contents into a FileConfig model."""
    data = read_toml(PROJECT_ROOT / "config.toml") or {}
    if not isinstance(data, dict):
        logger.warning("config.toml did not contain a table; using defaults.")
        data = {}
    if isinstance(data.get("global"), dict):
        data = data["global"]

    known = {f.name for f in fields(FileConfig)}
    for key in data:
        if key not in known:
            logger.warning(f"Ignoring unknown config.toml key '{key}'.")

    return FileConfig.from_dict(data)


@dataclass(frozen=True)
class Settings:
    """All runtime configuration settings, loaded from config.toml."""

    # Paths
    launchbox_root_dir: Path
    # Maps
    launchbox_platform_names: dict[str, str]
    launchbox_source_names: dict[str, str]

    @classmethod
    def load(cls, file: FileConfig) -> "Settings":
        """Build runtime settings from a FileConfig, applying defaults."""
        return cls(
            launchbox_root_dir=Path(file.launchbox_root_dir),
            launchbox_platform_names=file.launchbox_platform_names,
            launchbox_source_names=file.launchbox_source_names,
        )


settings = Settings.load(_load_file_config())


# --- Manifest Map ---


def _flatten_manifests(data: dict, prefix: str = "") -> dict[str, dict[str, Any]]:
    """Flatten nested manifests.toml tables into {key: manifest_config} entries."""
    flat: dict[str, dict[str, Any]] = {}
    for key, value in data.items():
        full_key = f"{prefix}{key}"
        if isinstance(value, dict):
            if "manifest_path" in value:
                flat[full_key] = value
            else:
                flat.update(_flatten_manifests(value, prefix=f"{full_key}."))
    return flat


MANIFESTS_TOML_PATH = PROJECT_ROOT / "manifests.toml"
MANIFEST_PATHS: dict[str, dict[str, Any]] = _flatten_manifests(read_toml(MANIFESTS_TOML_PATH) or {})

MANIFEST_NAMES: dict[str, str] = {m_id: m_info.get("manifest_name", m_id) for m_id, m_info in MANIFEST_PATHS.items()}
