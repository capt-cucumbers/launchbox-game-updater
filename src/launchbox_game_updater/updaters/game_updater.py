import logging
import ntpath
import sys
from pathlib import Path
from typing import Any

from launchbox_game_updater.core.utils import get_element_text, merge_dicts
from launchbox_game_updater.updaters.base_updater import BaseUpdater

logger = logging.getLogger(__name__)


def _join_path(base_dir: str, rel_path: str) -> str:
    """Join a relative path to base_dir preserving native Windows backslashes for Windows roots."""
    if sys.platform == "win32" or "\\" in base_dir or (len(base_dir) >= 2 and base_dir[1] == ":"):
        return ntpath.normpath(ntpath.join(base_dir, rel_path.replace("/", "\\")))
    return str(Path(base_dir) / rel_path)


def _is_uri_or_absolute(path_value: str) -> bool:
    """Return True if path_value is absolute, a UNC path, or a URL/URI scheme."""
    return Path(path_value).is_absolute() or ":" in path_value or "://" in path_value or path_value.startswith("\\\\")


class GameUpdater(BaseUpdater):
    """Import and update games from manifest JSON files into LaunchBox platform XML."""

    task_name = "games"
    should_save_xml = True

    def _process_game(
        self,
        platform_name: str,
        source_name: str | None,
        game_name: str | None,
        game_data: dict[str, Any],
        lb_game_id: str | None = None,
    ) -> None:
        """Import or update a single game in LaunchBox."""
        game_id = str(game_data.get("game_id") or "")

        game_dir = game_data.get("game_dir")
        is_installed = bool(game_data.get("is_installed", False))

        def resolve_path(p: str | None) -> str | None:
            if not p or _is_uri_or_absolute(p):
                return p
            return _join_path(game_dir, p) if is_installed and game_dir else p

        new_game_defaults: dict[str, Any] = {
            "game_id": game_id,
            "game_name": game_name,
            "game_dir": game_dir or "",
            "game_version": "",
            "application_path": "",
            "application_arguments": "",
            "config_app_path": "",
            "config_app_arguments": "",
            "is_installed": is_installed,
            "is_favorite": False,
            "is_broken": False,
            "is_portable": False,
            "is_hidden": False,
            "use_dosbox": False,
            "dosbox_config_path": "",
            "dosbox_version_path": "",
            "status": "",
            "progress": "",
            "platform": platform_name,
            "source": source_name,
            "release_date": "",
            "release_type": "",
            "description": "",
            "developer": "",
            "publisher": "",
            "region": "",
            "genre": "",
            "play_mode": "",
            "max_players": 1,
            "rating": "",
            "series": "",
            "video_url": "",
            "wikipedia_url": "",
            "manual_path": "",
            "music_path": "",
        }

        explicit_game_fields: dict[str, Any] = {
            "game_id": game_id,
            "game_name": game_name,
            "platform": platform_name,
        }
        if source_name:
            explicit_game_fields["source"] = source_name
        if "game_dir" in game_data and game_data["game_dir"] is not None:
            explicit_game_fields["game_dir"] = game_data["game_dir"]
        if "is_installed" in game_data and game_data["is_installed"] is not None:
            explicit_game_fields["is_installed"] = bool(game_data["is_installed"])
        for path_key in ("application_path", "config_app_path"):
            if path_key in game_data and game_data[path_key] is not None:
                explicit_game_fields[path_key] = resolve_path(game_data[path_key])
        for opt_key in (
            "game_version",
            "application_arguments",
            "config_app_arguments",
            "is_favorite",
            "is_broken",
            "is_portable",
            "is_hidden",
            "use_dosbox",
            "dosbox_config_path",
            "dosbox_version_path",
            "status",
            "progress",
        ):
            if opt_key in game_data and game_data[opt_key] is not None:
                explicit_game_fields[opt_key] = game_data[opt_key]

        metadata_info = self._get_metadata_info(game_data)

        # Check if game exists
        game_el = None
        if lb_game_id:
            game_el = self.lbm.games_by_id.get(lb_game_id)

        if game_el is None:
            game_el = self.lbm.get_game(game_name, source_name)

        # Update or add new game
        if game_el is not None:
            logger.info(f"Updating existing game '{game_name}'")
            update_data = merge_dicts(explicit_game_fields, metadata_info, keys=new_game_defaults.keys())
            game_el = self.lbm.update_game(game_el, update_data)
        else:
            logger.info(f"Adding new game '{game_name}'")
            import_data = merge_dicts(
                new_game_defaults, explicit_game_fields, metadata_info, keys=new_game_defaults.keys()
            )
            game_el = self.lbm.add_game(game_name, source_name, import_data, lb_game_id=lb_game_id)

        # Ensure we are working with the correct Game ID
        lb_game_id = get_element_text(game_el, "ID")

        # Update additional apps
        if is_installed:
            self._update_addl_apps(lb_game_id, game_name, source_name, game_dir, game_data)

        # Update custom fields
        self._update_custom_fields(lb_game_id, game_id, game_data)

        logger.info(f"Successfully processed game '{game_name}'")

    def _get_metadata_info(self, game_data: dict[str, Any]) -> dict[str, Any]:
        """Extract and format explicitly provided metadata from a manifest entry."""
        if not game_data:
            return {}

        metadata = game_data.get("metadata") or {}
        media = game_data.get("media") or {}
        result: dict[str, Any] = {}

        def fmt_list(val: Any) -> str:
            if isinstance(val, list):
                return "; ".join(str(item).strip() for item in val if item is not None and str(item).strip())
            return str(val or "").strip()

        def pick_age_rating(val: Any) -> str:
            if isinstance(val, list):
                cleaned = [str(item).strip() for item in val if item is not None and str(item).strip()]
                if not cleaned:
                    return ""
                return next((r for r in cleaned if "esrb" in r.lower()), cleaned[0])
            return str(val or "").strip()

        if "release_date" in metadata and metadata["release_date"] is not None:
            release_date = str(metadata["release_date"])
            if "T" in release_date:
                release_date = release_date.split("T")[0]
            result["release_date"] = release_date

        for key in ("release_type", "description", "video_url"):
            if key in metadata and metadata[key] is not None:
                result[key] = metadata[key]

        for src_key, dst_key in (
            ("developers", "developer"),
            ("publishers", "publisher"),
            ("series", "series"),
            ("regions", "region"),
            ("genres", "genre"),
            ("play_modes", "play_mode"),
        ):
            if src_key in metadata and metadata[src_key] is not None:
                formatted = fmt_list(metadata[src_key])
                if formatted:
                    result[dst_key] = formatted

        if "age_ratings" in metadata and metadata["age_ratings"] is not None:
            picked_rating = pick_age_rating(metadata["age_ratings"])
            if picked_rating:
                result["rating"] = picked_rating

        if "links" in metadata and isinstance(metadata["links"], dict):
            wiki_url = str(metadata["links"].get("wikipedia") or "").strip()
            if wiki_url:
                result["wikipedia_url"] = wiki_url

        if "max_players" in metadata and metadata["max_players"] is not None:
            result["max_players"] = metadata["max_players"]

        media_dir = media.get("media_dir") or metadata.get("metadata_dir")

        for field_key in ("manual_path", "music_path"):
            raw_val = media.get(field_key) if field_key in media else metadata.get(field_key)
            if raw_val is not None:
                if raw_val and media_dir and not _is_uri_or_absolute(raw_val):
                    result[field_key] = _join_path(str(media_dir), raw_val)
                else:
                    result[field_key] = raw_val

        return result

    def _update_addl_apps(
        self,
        lb_game_id: str | None,
        game_name: str | None,
        source_name: str | None,
        game_dir: str | None,
        game_data: dict[str, Any],
    ) -> None:
        """Update additional apps based on manifest data and overrides."""
        addl_apps = game_data.get("addl_apps", [])
        for app_data in addl_apps:
            if app_name := app_data.get("app_name"):
                self.lbm.add_or_update_addl_app(lb_game_id, app_name, app_data)

    def _update_custom_fields(self, lb_game_id: str | None, game_id: str, game_data: dict[str, Any]) -> None:
        """Update the custom fields for a game."""
        if game_id:
            self.lbm.add_or_update_custom_field(lb_game_id, "Game ID", game_id)
        for key, label in (
            ("source_id", "Source ID"),
            ("platform_id", "Platform ID"),
            ("metadata_source", "Metadata Source"),
            ("metadata_id", "Metadata ID"),
            ("media_source", "Media Source"),
            ("media_id", "Media ID"),
        ):
            if val := str(game_data.get(key) or "").strip():
                self.lbm.add_or_update_custom_field(lb_game_id, label, val)

        custom_fields = game_data.get("custom_fields", [])
        for field in custom_fields:
            if name := field.get("name"):
                value = field.get("value", "")
                self.lbm.add_or_update_custom_field(lb_game_id, name, value)
