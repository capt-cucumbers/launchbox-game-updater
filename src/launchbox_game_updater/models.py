from dataclasses import MISSING, dataclass, field, fields
from typing import Any, NotRequired, TypedDict


def _as_str(value: Any, default: str = "") -> str:
    """Coerce value to str, falling back to default when missing."""
    return str(value) if value is not None else default


def _as_dict(value: Any, default: dict[str, str] | None = None) -> dict[str, str]:
    """Coerce value to dict of strings, falling back to default when missing."""
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    return {} if default is None else default


def _as_bool(value: Any, default: bool = False) -> bool:
    """Coerce value to bool, falling back to default when missing."""
    if value is not None:
        if isinstance(value, bool):
            return value
        return str(value).lower() in ("true", "1", "yes", "on")
    return default


# --- Config ---


@dataclass(frozen=True)
class FileConfig:
    """Shape of config.toml — one field per documented key."""

    launchbox_root_dir: str = r"C:\LaunchBox"
    launchbox_platform_names: dict[str, str] = field(default_factory=dict)
    launchbox_source_names: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "FileConfig":
        """Build a FileConfig from raw TOML data, coercing values tolerantly."""
        if not isinstance(data, dict):
            data = {}
        return cls(
            launchbox_root_dir=_as_str(data.get("launchbox_root_dir"), r"C:\LaunchBox"),
            launchbox_platform_names=_as_dict(data.get("launchbox_platform_names")),
            launchbox_source_names=_as_dict(data.get("launchbox_source_names")),
        )


# --- Metadata ---


class ManifestMetadata(TypedDict):
    """Metadata block of a manifest entry."""

    game_id: NotRequired[str]
    source_id: NotRequired[str]
    source_name: NotRequired[str]
    platform_id: NotRequired[str]
    platform_name: NotRequired[str]
    metadata_dir: NotRequired[str]
    metadata_source: NotRequired[str]
    metadata_id: NotRequired[str]
    title: NotRequired[str]
    release_date: NotRequired[str]
    release_type: NotRequired[str]
    developers: NotRequired[list[str]]
    publishers: NotRequired[list[str]]
    regions: NotRequired[list[str]]
    genres: NotRequired[list[str]]
    play_modes: NotRequired[list[str]]
    features: NotRequired[list[str]]
    tags: NotRequired[list[str]]
    series: NotRequired[list[str]]
    age_ratings: NotRequired[list[str]]
    max_players: NotRequired[int]
    critic_score: NotRequired[int | None]
    community_score: NotRequired[int | None]
    video_url: NotRequired[str]
    links: NotRequired[dict[str, str]]
    description: NotRequired[str]
    field_sources: NotRequired[dict[str, str]]
    manual_path: NotRequired[str]
    music_path: NotRequired[str]
    media_dir: NotRequired[str]
    added_at: NotRequired[str]
    updated_at: NotRequired[str]


# --- Media ---


class ManifestMedia(TypedDict):
    """Media block of a manifest entry."""

    game_id: NotRequired[str]
    source_id: NotRequired[str]
    source_name: NotRequired[str]
    platform_id: NotRequired[str]
    platform_name: NotRequired[str]
    media_dir: NotRequired[str]
    media_source: NotRequired[str]
    media_id: NotRequired[str]
    manual_path: NotRequired[str]
    music_path: NotRequired[str]
    image_paths: NotRequired[dict[str, str]]
    video_paths: NotRequired[dict[str, str]]
    asset_sources: NotRequired[dict[str, Any]]
    added_at: NotRequired[str]
    updated_at: NotRequired[str]


# --- Additional Apps ---


class AdditionalApp(TypedDict):
    """Additional application entry in a manifest entry."""

    app_name: NotRequired[str]
    app_path: NotRequired[str]
    app_arguments: NotRequired[str]
    auto_run_after: NotRequired[bool]
    auto_run_before: NotRequired[bool]
    wait_for_exit: NotRequired[bool]
    priority: NotRequired[int]


# --- Manifests ---


class ManifestEntry(TypedDict):
    """A single game entry in a manifest JSON file."""

    game_id: str
    global_id: NotRequired[str]
    source_id: NotRequired[str]
    source_name: NotRequired[str]
    platform_id: NotRequired[str]
    platform_name: NotRequired[str]
    metadata_source: NotRequired[str]
    metadata_id: NotRequired[str]
    media_source: NotRequired[str]
    media_id: NotRequired[str]
    game_name: NotRequired[str]
    game_folder: NotRequired[str]
    game_dir: NotRequired[str]
    game_version: NotRequired[str]
    is_installed: NotRequired[bool]
    is_favorite: NotRequired[bool]
    is_broken: NotRequired[bool]
    is_portable: NotRequired[bool]
    is_hidden: NotRequired[bool]
    use_dosbox: NotRequired[bool]
    dosbox_config_path: NotRequired[str]
    dosbox_version_path: NotRequired[str]
    install_size_bytes: NotRequired[int | None]
    status: NotRequired[str]
    progress: NotRequired[str]
    application_path: NotRequired[str]
    application_arguments: NotRequired[str]
    config_app_path: NotRequired[str]
    config_app_arguments: NotRequired[str]
    metadata: NotRequired[ManifestMetadata]
    media: NotRequired[ManifestMedia]
    addl_apps: NotRequired[list[AdditionalApp]]
    custom_fields: NotRequired[list[dict[str, str]]]
    extras: NotRequired[dict[str, Any]]
    added_at: NotRequired[str]
    updated_at: NotRequired[str]


class ManifestConfig(TypedDict):
    """A manifest mapping entry in manifests.toml."""

    manifest_name: str
    manifest_path: str


# --- Input ---


_BOOL_FIELDS = {
    "is_installed",
    "is_favorite",
    "is_broken",
    "is_portable",
    "is_hidden",
    "use_dosbox",
}


@dataclass
class GameInput:
    """Validated game input for direct CLI mode."""

    game_id: str
    source_id: str = ""
    source_name: str = ""
    platform_id: str = ""
    platform_name: str = ""
    metadata_source: str = ""
    metadata_id: str = ""
    media_source: str = ""
    media_id: str = ""
    game_name: str | None = None
    game_dir: str = ""
    game_version: str = ""
    is_installed: bool = False
    application_path: str = ""
    application_arguments: str = ""
    config_app_path: str = ""
    config_app_arguments: str = ""
    is_favorite: bool | None = None
    is_broken: bool | None = None
    is_portable: bool | None = None
    is_hidden: bool | None = None
    use_dosbox: bool | None = None
    dosbox_config_path: str = ""
    dosbox_version_path: str = ""
    status: str | None = None
    progress: str | None = None
    global_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    media: dict[str, Any] = field(default_factory=dict)
    addl_apps: list[dict[str, Any]] = field(default_factory=list)
    custom_fields: list[dict[str, str]] = field(default_factory=list)
    extras: dict[str, Any] = field(default_factory=dict)
    added_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_dict(cls, data: Any) -> "GameInput":
        """Build a GameInput from raw dict data, requiring game_id."""
        if not isinstance(data, dict):
            raise ValueError("Game input must be a JSON object.")
        if not data.get("game_id"):
            raise ValueError("Game input is missing required key 'game_id'.")
        values: dict[str, Any] = {}
        for f in fields(cls):
            raw = data.get(f.name)
            if raw is None:
                values[f.name] = f.default_factory() if f.default is MISSING else f.default
            elif f.name in _BOOL_FIELDS:
                values[f.name] = _as_bool(raw)
            elif f.name in ("metadata", "media", "extras"):
                if not isinstance(raw, dict):
                    raise ValueError(f"Game input field '{f.name}' must be an object.")
                values[f.name] = raw
            elif f.name in ("addl_apps", "custom_fields"):
                if not isinstance(raw, list):
                    raise ValueError(f"Game input field '{f.name}' must be a list.")
                values[f.name] = raw
            else:
                values[f.name] = raw
        return cls(**values)
