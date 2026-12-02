import logging
from pathlib import Path
from typing import Any

from launchbox_game_updater.core import config
from launchbox_game_updater.core.helpers import (
    get_platform_id,
    get_platform_name,
    get_source_id,
    get_source_name,
)
from launchbox_game_updater.core.utils import read_json
from launchbox_game_updater.models import ManifestConfig
from launchbox_game_updater.services.launchbox_manager import LaunchBoxManager

logger = logging.getLogger(__name__)


class BaseUpdater:
    """Base class handling manifest reading, filtering, and per-game dispatch."""

    task_name: str = "items"
    should_save_xml: bool = False

    def __init__(self, lb_root_dir: str | Path | None = None, check_lb_running: bool = True) -> None:
        self.lbm = LaunchBoxManager(
            lb_root_dir=lb_root_dir or config.settings.launchbox_root_dir,
            platform_names=config.settings.launchbox_platform_names,
            source_names=config.settings.launchbox_source_names,
            check_lb_running=check_lb_running,
        )

    def update_from_manifests(
        self,
        manifest_configs: dict[str, ManifestConfig],
        filter_game_id: str | None = None,
        filter_platform_id: str | None = None,
        filter_source_id: str | None = None,
    ) -> None:
        """Update items for all configured manifests."""
        for manifest_key, manifest_config in manifest_configs.items():
            self.update_from_manifest(
                manifest_key,
                manifest_config,
                filter_game_id=filter_game_id,
                filter_platform_id=filter_platform_id,
                filter_source_id=filter_source_id,
            )

    def update_from_manifest(
        self,
        manifest_key: str,
        manifest_config: ManifestConfig,
        filter_game_id: str | None = None,
        filter_platform_id: str | None = None,
        filter_source_id: str | None = None,
    ) -> None:
        """Update items for a single manifest configuration using a manifest file."""
        manifest_path = manifest_config.get("manifest_path")
        self._update_from_manifest(
            manifest_path,
            filter_game_id=filter_game_id,
            filter_platform_id=filter_platform_id,
            filter_source_id=filter_source_id,
        )

    def _update_from_manifest(
        self,
        manifest_path: str | None,
        filter_game_id: str | None = None,
        filter_platform_id: str | None = None,
        filter_source_id: str | None = None,
    ) -> None:
        """Read the manifest JSON, apply filters, and update each game by platform."""
        resolved_path: Path | None = None
        if manifest_path:
            candidate = Path(manifest_path)
            resolved_path = candidate if candidate.is_absolute() else config.PROJECT_ROOT / candidate
        if not resolved_path or not resolved_path.exists():
            logger.error(f"Manifest file not found: {resolved_path or manifest_path}")
            return

        manifest_data = read_json(resolved_path) or {}
        if not manifest_data:
            logger.error(f"Manifest file is empty: {manifest_path}")
            return

        # Normalize filter_platform_id
        target_platform_id = None
        if filter_platform_id:
            if get_platform_name(filter_platform_id):
                target_platform_id = filter_platform_id
            else:
                target_platform_id = get_platform_id(filter_platform_id) or filter_platform_id

        # Normalize filter_source_id
        target_source_id = None
        if filter_source_id:
            if get_source_name(filter_source_id):
                target_source_id = filter_source_id
            else:
                target_source_id = get_source_id(filter_source_id) or filter_source_id

        # Filter and group manifest data
        platform_groups: dict[str, dict[str, Any]] = {}
        for entry_id, manifest_entry in manifest_data.items():
            game_id = str(manifest_entry.get("game_id") or entry_id)
            if filter_game_id and game_id != filter_game_id:
                continue

            # Filter by target_source_id
            source_id = str(manifest_entry.get("source_id") or "").strip()
            explicit_source_name = str(manifest_entry.get("source_name") or "").strip()
            if not source_id and explicit_source_name:
                source_id = get_source_id(explicit_source_name) or ""
            if target_source_id and (not source_id or source_id.lower() != target_source_id.lower()):
                continue

            platform_id = str(manifest_entry.get("platform_id") or "").strip()
            explicit_platform_name = str(manifest_entry.get("platform_name") or "").strip()
            if not platform_id and explicit_platform_name:
                platform_id = get_platform_id(explicit_platform_name) or ""
            if not platform_id:
                logger.warning(f"Game '{manifest_entry.get('game_name')}' missing platform_id. Skipping.")
                continue

            platform_name = get_platform_name(platform_id) or explicit_platform_name
            if not platform_name:
                logger.warning(
                    f"Unknown platform '{platform_id}' for game '{manifest_entry.get('game_name')}'. Skipping."
                )
                continue

            # Filter by target_platform_id
            if target_platform_id and platform_id.lower() != target_platform_id.lower():
                continue

            if platform_id not in platform_groups:
                platform_groups[platform_id] = {
                    "platform_name": platform_name,
                    "games": {},
                }
            entry_copy = manifest_entry.copy()
            entry_copy.setdefault("game_id", game_id)
            entry_copy.setdefault("platform_id", platform_id)
            entry_copy.setdefault("platform_name", platform_name)
            if source_id:
                entry_copy.setdefault("source_id", source_id)
            platform_groups[platform_id]["games"][game_id] = entry_copy

        total_games = sum(len(group["games"]) for group in platform_groups.values())
        if not total_games:
            return

        logger.info(f"Updating {self.task_name} for {total_games} games from manifest...")

        processed_games = 0

        for platform_id, group_info in platform_groups.items():
            platform_name = group_info["platform_name"]
            games_group = group_info["games"]

            # Load platform XML
            try:
                self.lbm.load_xml(platform_id, platform_name=platform_name)
            except Exception as e:
                logger.error(f"Failed to load XML for platform '{platform_name}' ({platform_id}). Skipping. Error: {e}")
                continue

            logger.info(f"Processing {len(games_group)} games for platform '{platform_name}'...")

            # Iterate through manifest games for this platform
            for i, (game_id, manifest_entry) in enumerate(games_group.items(), 1):
                game_name = manifest_entry.get("game_name")

                logger.info(f"[{i}/{len(games_group)}] Processing game '{game_name}' ({game_id})...")

                game_data = manifest_entry.copy()

                # Action callback
                self._process_game(
                    platform_name,
                    source_name=self._resolve_source_name(game_data),
                    game_name=game_name,
                    game_data=game_data,
                    lb_game_id=game_data.get("global_id"),
                )
                processed_games += 1

            if self.should_save_xml:
                self.lbm.save_xml(platform_id)

        logger.info(f"Successfully updated {self.task_name} for {processed_games} of {total_games} games from manifest")

    @staticmethod
    def _resolve_source_name(game_data: dict[str, Any]) -> str | None:
        """Resolve LaunchBox source display name from source_name or source_id config map."""
        explicit = str(game_data.get("source_name") or "").strip()
        if explicit:
            return explicit
        source_id = str(game_data.get("source_id") or "").strip()
        if not source_id:
            return None
        return get_source_name(source_id) or source_id

    def update_from_game_dict(self, game_dict: dict[str, Any]) -> None:
        """Update a single game directly from a parsed dictionary."""
        platform_id = str(game_dict.get("platform_id") or "").strip()
        explicit_platform_name = str(game_dict.get("platform_name") or "").strip()
        if not platform_id and explicit_platform_name:
            platform_id = get_platform_id(explicit_platform_name) or ""
        if not platform_id:
            raise ValueError("Game data is missing 'platform_id' field.")

        platform_name = get_platform_name(platform_id) or explicit_platform_name
        if not platform_name:
            raise ValueError(f"Unknown platform '{platform_id}'.")

        source_name = self._resolve_source_name(game_dict)
        game_name = str(game_dict.get("game_name") or "").strip()
        if not game_name:
            raise ValueError("Game data is missing 'game_name' field.")

        self.lbm.load_xml(platform_id, platform_name=platform_name)

        payload = game_dict if game_dict.get("platform_id") else {**game_dict, "platform_id": platform_id}
        self._process_game(
            platform_name,
            source_name=source_name,
            game_name=game_name,
            game_data=payload,
            lb_game_id=game_dict.get("global_id"),
        )

        if self.should_save_xml:
            self.lbm.save_xml(platform_id)

    def _process_game(
        self,
        platform_name: str,
        source_name: str | None,
        game_name: str | None,
        game_data: dict[str, Any],
        lb_game_id: str | None = None,
    ) -> None:
        """Process a single game for the platform; implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement _process_game")
