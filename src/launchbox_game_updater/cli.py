import argparse
import json
import sys
from dataclasses import asdict

from launchbox_game_updater import tasks
from launchbox_game_updater.core.config import MANIFEST_PATHS
from launchbox_game_updater.core.logger import setup_logger
from launchbox_game_updater.core.utils import enable_ansi_utf8
from launchbox_game_updater.models import GameInput, ManifestConfig

enable_ansi_utf8()


def main() -> None:
    """Parse CLI arguments and dispatch to the requested mode."""
    # Common parser for shared action flags
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose (DEBUG) logging",
    )
    common_parser.add_argument(
        "--update-game",
        action="store_true",
        help="Update games in LaunchBox platform XML",
    )
    common_parser.add_argument(
        "--update-media",
        action="store_true",
        help="Update media files in LaunchBox",
    )

    # Main parser
    parser = argparse.ArgumentParser(description="LaunchBox Game and Media Updater CLI tool")

    # Subparsers for commands/modes
    subparsers = parser.add_subparsers(dest="mode", help="Execution mode command")

    # 1. Manifest subcommand
    manifest_parser = subparsers.add_parser(
        "manifest",
        parents=[common_parser],
        help="Process games using configurations defined in manifest files",
    )
    manifest_parser.add_argument(
        "--manifest-id",
        "-m",
        type=str,
        help="Specific manifest ID to process (e.g. 'windows.local'). If omitted, all manifests are processed.",
    )
    manifest_parser.add_argument("--game-id", "-g", type=str, help="Specific Game ID of game to process")
    manifest_parser.add_argument(
        "--platform-id",
        "-p",
        type=str,
        help="Platform ID to filter by (e.g. 'windows')",
    )
    manifest_parser.add_argument(
        "--source-id",
        "-s",
        type=str,
        help="Source ID to filter by (e.g. 'local')",
    )

    # 2. Direct subcommand
    subparsers.add_parser(
        "direct",
        parents=[common_parser],
        help="Process a single game using JSON configuration from stdin",
    )

    args = parser.parse_args()

    if not args.mode:
        args.mode = "manifest"

    logger = setup_logger(verbose=getattr(args, "verbose", False))

    # Default to both actions if neither is specified
    run_update_game = getattr(args, "update_game", False)
    run_update_media = getattr(args, "update_media", False)
    if not run_update_game and not run_update_media:
        run_update_game = True
        run_update_media = True

    # Direct mode execution
    if args.mode == "direct":
        try:
            raw_data = sys.stdin.read()
            if not raw_data.strip():
                logger.error("No stdin data provided.")
                sys.exit(1)
            raw_dict = json.loads(raw_data)

            game = GameInput.from_dict(raw_dict)
            game_dict = asdict(game)
        except json.JSONDecodeError:
            logger.error("Input is not valid JSON.")
            sys.exit(1)
        except ValueError as e:
            logger.error(f"Validation failed: {e}")
            sys.exit(1)

        # Run direct updates
        try:
            if run_update_game and run_update_media:
                tasks.run_update_all_from_dict_task(game_dict)
            elif run_update_game:
                tasks.run_update_games_from_dict_task(game_dict)
            elif run_update_media:
                tasks.run_media_update_from_dict_task(game_dict)
        except Exception:
            sys.exit(1)
        return

    # Manifest mode execution
    configs: dict[str, ManifestConfig] = MANIFEST_PATHS
    if not configs:
        logger.error("No configurations found in manifests.toml")
        sys.exit(1)

    # Resolve target configs
    manifest_id = getattr(args, "manifest_id", None)
    if manifest_id:
        if manifest_id not in configs:
            logger.error(f"Could not find configuration matching manifest ID: '{manifest_id}'")
            sys.exit(1)
        manifest_configs = {manifest_id: configs[manifest_id]}
    else:
        manifest_configs = configs

    # Execute selected actions
    filter_game_id = getattr(args, "game_id", None)
    filter_platform_id = getattr(args, "platform_id", None)
    filter_source_id = getattr(args, "source_id", None)
    try:
        if run_update_game and run_update_media:
            tasks.run_update_all_task(
                manifest_configs,
                filter_game_id=filter_game_id,
                filter_platform_id=filter_platform_id,
                filter_source_id=filter_source_id,
            )
        elif run_update_game:
            tasks.run_update_games_task(
                manifest_configs,
                filter_game_id=filter_game_id,
                filter_platform_id=filter_platform_id,
                filter_source_id=filter_source_id,
            )
        elif run_update_media:
            tasks.run_media_update_task(
                manifest_configs,
                filter_game_id=filter_game_id,
                filter_platform_id=filter_platform_id,
                filter_source_id=filter_source_id,
            )
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()
