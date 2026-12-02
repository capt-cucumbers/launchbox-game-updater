import contextlib
import logging
import shutil
from pathlib import Path
from typing import Any

from launchbox_game_updater.core.utils import get_element_text
from launchbox_game_updater.updaters.base_updater import BaseUpdater

logger = logging.getLogger(__name__)


def _split_media_role(media_type: str) -> tuple[str, str]:
    """Split a media key such as 'cover-02' into base type and index suffix."""
    if "-" in media_type:
        base_type, index = media_type.rsplit("-", 1)
        if index.isdigit():
            return base_type, f"-{index}"
    return media_type, ""


def _resolve_existing_media(
    paths_dict: dict[str, Any] | None, media_dir: str | None, metadata_dir: str | None
) -> dict[str, Path]:
    """Resolve existing local source media file paths from media_dir or metadata_dir."""
    media_map: dict[str, Path] = {}
    if not (media_dir or metadata_dir) or not paths_dict:
        return media_map
    for m_type, rel_path in paths_dict.items():
        if not rel_path:
            continue
        candidate = Path(media_dir) / rel_path if media_dir else None
        if (candidate is None or not candidate.is_file()) and metadata_dir:
            candidate = Path(metadata_dir) / rel_path
        if candidate is not None and candidate.is_file():
            media_map[m_type] = candidate
    return media_map


def _should_skip_copy(source_path: Path, destination_path: Path) -> bool:
    """Return True when destination already exists with matching size and non-older mtime."""
    if not destination_path.is_file():
        return False
    src_stat = source_path.stat()
    dst_stat = destination_path.stat()
    return src_stat.st_size == dst_stat.st_size and src_stat.st_mtime <= dst_stat.st_mtime


class MediaUpdater(BaseUpdater):
    """Update LaunchBox media files from source directories."""

    task_name = "media"
    should_save_xml = False

    def _copy_media_bucket(
        self,
        media_map: dict[str, Path],
        lb_base_dir: Path,
        folder_map: dict[str, str],
        lb_game_id: str,
        game_name: str | None,
        kind: str,
        fallback_capitalize: bool = False,
    ) -> None:
        """Stage image or video assets into LaunchBox subfolders with skip and extension cleanup."""
        for media_type, source_path in media_map.items():
            base_media_type, suffix = _split_media_role(media_type)
            sub_folder = folder_map.get(base_media_type)
            if not sub_folder:
                if not fallback_capitalize:
                    continue
                sub_folder = base_media_type.capitalize()

            destination_dir = lb_base_dir / sub_folder
            destination_dir.mkdir(parents=True, exist_ok=True)

            stem = f"{lb_game_id}{suffix}"
            ext = source_path.suffix
            destination_path = destination_dir / f"{stem}{ext}"

            # Remove stale assets with a different extension for the same exact stem.
            for existing in destination_dir.glob(f"{stem}.*"):
                if existing != destination_path and existing.stem == stem and existing.is_file():
                    with contextlib.suppress(OSError):
                        existing.unlink()

            if _should_skip_copy(source_path, destination_path):
                logger.debug(f"  Skipped unchanged {kind} '{media_type}' for game '{game_name}'")
                continue

            try:
                shutil.copy2(source_path, destination_path)
                logger.info(f"  Copied {kind} '{media_type}' for game '{game_name}' to LaunchBox: {stem}{ext}")
            except Exception as e:
                logger.error(f"  Failed to copy {kind} '{media_type}' for game '{game_name}': {e}")

    def _process_game(
        self,
        platform_name: str,
        source_name: str | None,
        game_name: str | None,
        game_data: dict[str, Any],
        lb_game_id: str | None = None,
    ) -> None:
        """Update media for a single game in LaunchBox."""
        game_el = self.lbm.games_by_id.get(lb_game_id) if lb_game_id else None
        if game_el is None:
            game_el = self.lbm.get_game(game_name, source_name)
        if game_el is None:
            logger.info(f"  Game '{game_name}' not found in LaunchBox. Skipping media update.")
            return

        resolved_lb_id = get_element_text(game_el, "ID")
        if not resolved_lb_id:
            return

        metadata = game_data.get("metadata") or {}
        media = game_data.get("media") or {}
        metadata_dir = metadata.get("metadata_dir")
        media_dir = media.get("media_dir")

        image_map = _resolve_existing_media(media.get("image_paths", {}), media_dir, metadata_dir)
        video_map = _resolve_existing_media(media.get("video_paths", {}), media_dir, metadata_dir)

        if image_map:
            self._copy_media_bucket(
                image_map,
                Path(self.lbm.lb_media_dir) / platform_name,
                self.lbm.LAUNCHBOX_IMAGE_FOLDER_PRIMARY_MAP,
                resolved_lb_id,
                game_name,
                kind="image",
            )

        if video_map:
            self._copy_media_bucket(
                video_map,
                Path(self.lbm.lb_root_dir) / "Videos" / platform_name,
                self.lbm.LAUNCHBOX_VIDEO_FOLDER_PRIMARY_MAP,
                resolved_lb_id,
                game_name,
                kind="video",
                fallback_capitalize=True,
            )
