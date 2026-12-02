import logging
from typing import Any

from launchbox_game_updater.models import ManifestConfig
from launchbox_game_updater.updaters.game_updater import GameUpdater
from launchbox_game_updater.updaters.media_updater import MediaUpdater

logger = logging.getLogger(__name__)


# --- Games ---


def run_update_games_task(
    manifest_configs: dict[str, ManifestConfig],
    filter_game_id: str | None = None,
    filter_platform_id: str | None = None,
    filter_source_id: str | None = None,
) -> None:
    """Update games in LaunchBox for all configured manifest files."""
    logger.info(">>> RUNNING GAMES UPDATE <<<")
    try:
        updater = GameUpdater()
        updater.update_from_manifests(
            manifest_configs,
            filter_game_id=filter_game_id,
            filter_platform_id=filter_platform_id,
            filter_source_id=filter_source_id,
        )
        logger.info("Games update complete!")
    except Exception as e:
        logger.exception("Games update process failed")
        logger.error(f"Games update failed: {e}")
        raise


def run_update_games_from_dict_task(game_dict: dict[str, Any]) -> None:
    """Update games in LaunchBox for a single game dict."""
    logger.info(">>> RUNNING DIRECT GAMES UPDATE FROM DICT <<<")
    try:
        updater = GameUpdater()
        updater.update_from_game_dict(game_dict)
        logger.info("Direct game update complete!")
    except Exception as e:
        logger.exception("Direct game update failed")
        logger.error(f"Direct game update failed: {e}")
        raise


# --- Media ---


def run_media_update_task(
    manifest_configs: dict[str, ManifestConfig],
    filter_game_id: str | None = None,
    filter_platform_id: str | None = None,
    filter_source_id: str | None = None,
) -> None:
    """Update media files in LaunchBox for all configured manifest files."""
    logger.info(">>> RUNNING MEDIA UPDATE <<<")
    try:
        updater = MediaUpdater()
        updater.update_from_manifests(
            manifest_configs,
            filter_game_id=filter_game_id,
            filter_platform_id=filter_platform_id,
            filter_source_id=filter_source_id,
        )
        logger.info("Media update complete!")
    except Exception as e:
        logger.exception("Media update process failed")
        logger.error(f"Media update failed: {e}")
        raise


def run_media_update_from_dict_task(game_dict: dict[str, Any]) -> None:
    """Update media files in LaunchBox for a single game dict."""
    logger.info(">>> RUNNING DIRECT MEDIA UPDATE FROM DICT <<<")
    try:
        updater = MediaUpdater()
        updater.update_from_game_dict(game_dict)
        logger.info("Direct media update complete!")
    except Exception as e:
        logger.exception("Direct media update failed")
        logger.error(f"Direct media update failed: {e}")
        raise


# --- Both ---


def run_update_all_task(
    manifest_configs: dict[str, ManifestConfig],
    filter_game_id: str | None = None,
    filter_platform_id: str | None = None,
    filter_source_id: str | None = None,
) -> None:
    """Update games and media in LaunchBox for all configured manifest files."""
    logger.info(">>> RUNNING GAMES & MEDIA UPDATE <<<")
    try:
        game_updater = GameUpdater()
        game_updater.update_from_manifests(
            manifest_configs,
            filter_game_id=filter_game_id,
            filter_platform_id=filter_platform_id,
            filter_source_id=filter_source_id,
        )

        media_updater = MediaUpdater()
        media_updater.update_from_manifests(
            manifest_configs,
            filter_game_id=filter_game_id,
            filter_platform_id=filter_platform_id,
            filter_source_id=filter_source_id,
        )
        logger.info("Games and media update complete!")
    except Exception as e:
        logger.exception("Unified update process failed")
        logger.error(f"Process failed: {e}")
        raise


def run_update_all_from_dict_task(game_dict: dict[str, Any]) -> None:
    """Update games and media in LaunchBox for a single game dict."""
    logger.info(">>> RUNNING DIRECT GAMES & MEDIA UPDATE FROM DICT <<<")
    try:
        game_updater = GameUpdater()
        game_updater.update_from_game_dict(game_dict)

        media_updater = MediaUpdater()
        media_updater.update_from_game_dict(game_dict)
        logger.info("Direct games and media update complete!")
    except Exception as e:
        logger.exception("Direct unified update failed")
        logger.error(f"Direct unified update failed: {e}")
        raise
