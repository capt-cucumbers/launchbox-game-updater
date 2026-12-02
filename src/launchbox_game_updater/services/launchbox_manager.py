import contextlib
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, ClassVar

logger = logging.getLogger(__name__)


class LaunchBoxManager:
    """Manage LaunchBox platform XML files and media file lookups."""

    LAUNCHBOX_GAME_ELEMENT_FIELD_MAP: ClassVar[dict[str, str]] = {
        "game_name": "Title",
        "game_dir": "RootFolder",
        "game_version": "Version",
        "application_path": "ApplicationPath",
        "application_arguments": "CommandLine",
        "config_app_path": "ConfigurationPath",
        "config_app_arguments": "ConfigurationCommandLine",
        "is_installed": "Installed",
        "is_favorite": "Favorite",
        "is_broken": "Broken",
        "is_portable": "Portable",
        "is_hidden": "Hide",
        "use_dosbox": "UseDosBox",
        "dosbox_config_path": "DosBoxConfigurationPath",
        "dosbox_version_path": "CustomDosBoxVersionPath",
        "status": "Status",
        "progress": "Progress",
        "platform": "Platform",
        "source": "Source",
        "release_date": "ReleaseDate",  # Format: YYYY-MM-DD
        "release_type": "ReleaseType",
        "developer": "Developer",  # Separator: "; "
        "publisher": "Publisher",  # Separator: "; "
        "region": "Region",
        "genre": "Genre",
        "play_mode": "PlayMode",
        "max_players": "MaxPlayers",
        "rating": "Rating",
        "series": "Series",
        "video_url": "VideoUrl",
        "wikipedia_url": "WikipediaURL",
        "manual_path": "ManualPath",
        "music_path": "MusicPath",
    }
    LAUNCHBOX_ADDL_APP_ELEMENT_FIELD_MAP: ClassVar[dict[str, str]] = {
        "app_name": "Name",
        "app_path": "ApplicationPath",
        "app_arguments": "CommandLine",
        "auto_run_before": "AutoRunBefore",
        "auto_run_after": "AutoRunAfter",
        "wait_for_exit": "WaitForExit",
        "priority": "Priority",
    }
    LAUNCHBOX_CUSTOM_FIELD_ELEMENT_FIELD_MAP: ClassVar[dict[str, str]] = {
        "value": "Value",
    }
    LAUNCHBOX_IMAGE_FOLDER_MAP: ClassVar[dict[str, str]] = {
        "advertisement_flyer_back": "Advertisement Flyer - Back",
        "advertisement_flyer_front": "Advertisement Flyer - Front",
        "amazon_background": "Amazon Background",
        "amazon_poster": "Amazon Poster",
        "amazon_screenshot": "Amazon Screenshot",
        "arcade_cabinet": "Arcade - Cabinet",
        "arcade_circuit_board": "Arcade - Circuit Board",
        "arcade_control_panel": "Arcade - Control Panel",
        "arcade_controls_information": "Arcade - Controls Information",
        "arcade_marquee": "Arcade - Marquee",
        "back": "Back",
        "banner": "Banner",
        "box_3d": "Box - 3D",
        "box_back_reconstructed": "Box - Back - Reconstructed",
        "box_front_reconstructed": "Box - Front - Reconstructed",
        "box_full": "Box - Full",
        "box_spine": "Box - Spine",
        "cart_3d": "Cart - 3D",
        "cart_back": "Cart - Back",
        "cart_front": "Cart - Front",
        "clear_logo": "Clear Logo",
        "disc": "Disc",
        "epic_games_background": "Epic Games Background",
        "epic_games_poster": "Epic Games Poster",
        "epic_games_screenshot": "Epic Games Screenshot",
        "fanart": "Fanart",
        "fanart_box_back": "Fanart - Box - Back",
        "fanart_box_front": "Fanart - Box - Front",
        "fanart_cart_back": "Fanart - Cart - Back",
        "fanart_cart_front": "Fanart - Cart - Front",
        "fanart_disc": "Fanart - Disc",
        "front": "Front",
        "gog_poster": "GOG Poster",
        "gog_screenshot": "GOG Screenshot",
        "icon": "Icon",
        "origin_background": "Origin Background",
        "origin_poster": "Origin Poster",
        "origin_screenshot": "Origin Screenshot",
        "poster": "Poster",
        "screenshot": "Screenshot",
        "screenshot_game_over": "Screenshot - Game Over",
        "screenshot_game_select": "Screenshot - Game Select",
        "screenshot_game_title": "Screenshot - Game Title",
        "screenshot_high_scores": "Screenshot - High Scores",
        "square": "Square",
        "steam_banner": "Steam Banner",
        "steam_poster": "Steam Poster",
        "steam_screenshot": "Steam Screenshot",
        "uplay_background": "Uplay Background",
        "uplay_thumbnail": "Uplay Thumbnail",
    }
    LAUNCHBOX_IMAGE_FOLDER_CATEGORY_MAP: ClassVar[dict[str, list[str]]] = {
        "background": [
            "Amazon Background",
            "Epic Games Background",
            "Fanart",
            "Origin Background",
            "Uplay Background",
        ],
        "cover": [
            "Amazon Poster",
            "Epic Games Poster",
            "Front",
            "GOG Poster",
            "Origin Poster",
            "Poster",
            "Square",
            "Steam Poster",
        ],
        "hero": [
            "Banner",
            "Steam Banner",
        ],
        "icon": ["Icon", "Uplay Thumbnail"],
        "logo": ["Clear Logo"],
        "screenshot": [
            "Amazon Screenshot",
            "Epic Games Screenshot",
            "GOG Screenshot",
            "Origin Screenshot",
            "Screenshot",
            "Screenshot - Game Over",
            "Screenshot - Game Select",
            "Screenshot - Game Title",
            "Screenshot - High Scores",
            "Steam Screenshot",
        ],
        "uncategorized": [
            "Advertisement Flyer - Back",
            "Advertisement Flyer - Front",
            "Arcade - Cabinet",
            "Arcade - Circuit Board",
            "Arcade - Control Panel",
            "Arcade - Controls Information",
            "Arcade - Marquee",
            "Back",
            "Box - 3D",
            "Box - Back - Reconstructed",
            "Box - Front - Reconstructed",
            "Box - Full",
            "Box - Spine",
            "Cart - 3D",
            "Cart - Back",
            "Cart - Front",
            "Disc",
            "Fanart - Box - Back",
            "Fanart - Box - Front",
            "Fanart - Cart - Back",
            "Fanart - Cart - Front",
            "Fanart - Disc",
        ],
    }
    LAUNCHBOX_VIDEO_FOLDER_CATEGORY_MAP: ClassVar[dict[str, list[str]]] = {
        "video": [
            "Marquee",
            "Recordings",
            "Theme",
            "Trailer",
        ],
    }
    LAUNCHBOX_IMAGE_FOLDER_PRIMARY_MAP: ClassVar[dict[str, str]] = {
        "background": "Fanart",
        "cover": "Poster",
        "hero": "Banner",
        "icon": "Icon",
        "logo": "Clear Logo",
        "screenshot": "Screenshot",
        "box_back": "Back",
        "box_3d": "Box - 3D",
        "box_full": "Box - Full",
        "box_spine": "Box - Spine",
        "cart_front": "Cart - Front",
        "cart_back": "Cart - Back",
        "cart_3d": "Cart - 3D",
        "disc": "Disc",
        "screenshot_game_title": "Screenshot - Game Title",
        "screenshot_game_over": "Screenshot - Game Over",
        "screenshot_game_select": "Screenshot - Game Select",
        "screenshot_high_scores": "Screenshot - High Scores",
        "advertisement_flyer_front": "Advertisement Flyer - Front",
        "advertisement_flyer_back": "Advertisement Flyer - Back",
    }
    LAUNCHBOX_VIDEO_FOLDER_PRIMARY_MAP: ClassVar[dict[str, str]] = {
        "marquee": "Marquee",
        "recordings": "Recordings",
        "theme": "Theme",
        "trailer": "Trailer",
    }
    WINDOWS_ILLEGAL_FILESYSTEM_CHARS: ClassVar[list[str]] = ["<", ">", ":", '"', "/", "\\", "|", "?", "*"]
    LAUNCHBOX_ILLEGAL_MEDIA_CHARS: ClassVar[list[str]] = [*WINDOWS_ILLEGAL_FILESYSTEM_CHARS, "'"]

    def __init__(
        self,
        lb_root_dir: str | Path,
        platform_names: dict[str, str] | None = None,
        source_names: dict[str, str] | None = None,
        check_lb_running: bool = True,
    ) -> None:
        """
        Initialize the LaunchBox manager.
        Args:
            lb_root_dir: Root directory of LaunchBox.
            platform_names: Map of platform IDs to display names.
            source_names: Map of source IDs to display names.
            check_lb_running: Whether to raise if LaunchBox is currently running. Defaults to True.
        """
        if check_lb_running and self._check_lb_running():
            raise RuntimeError("LaunchBox is currently running. Please close LaunchBox.")

        self.lb_root_dir: str | Path = lb_root_dir
        self.lb_platforms_dir: str = str(Path(self.lb_root_dir) / "Data" / "Platforms")
        self.lb_media_dir: str = str(Path(self.lb_root_dir) / "Images")

        self.platform_names: dict[str, str] | None = platform_names
        self.source_names: dict[str, str] | None = source_names

        self.root: ET.Element | None = None
        self.tree: ET.ElementTree | None = None

        self.lb_xml_path: str | None = None

        # XML Caching
        self.xml_cache: dict[str, dict[str, Any]] = {}
        self.current_platform: str | None = None

        # Indexes
        self.games_by_id: dict[str, ET.Element] = {}
        self.games_lookup: dict[tuple[str | None, str | None], ET.Element] = {}
        self.addl_apps_lookup: dict[tuple[str | None, str | None], ET.Element] = {}
        self.custom_fields_lookup: dict[tuple[str | None, str | None], ET.Element] = {}

    def load_xml(self, platform_id: str, force_reload: bool = False, platform_name: str | None = None) -> str:
        """
        Load the platform XML file for a given LaunchBox platform.
        Args:
            platform_id: The platform ID (e.g. 'windows', 'ms-dos').
            force_reload: Whether to force a reload even if already loaded.
            platform_name: Optional explicit LaunchBox platform display name fallback.
        Returns:
            The absolute path to the loaded XML file.
        """
        resolved_name = (
            self.platform_names[platform_id]
            if self.platform_names and platform_id in self.platform_names
            else (platform_name or platform_id)
        )
        xml_path = str(Path(self.lb_platforms_dir) / f"{resolved_name}.xml")

        # Check if already active and matches
        if (
            not force_reload
            and self.current_platform == platform_id
            and self.lb_xml_path == xml_path
            and self.root is not None
        ):
            return self.lb_xml_path

        # Check cache
        if not force_reload and platform_id in self.xml_cache:
            cache = self.xml_cache[platform_id]
            self.tree = cache["tree"]
            self.root = cache["root"]
            self.games_by_id = cache["games_by_id"]
            self.games_lookup = cache["games_lookup"]
            self.addl_apps_lookup = cache["addl_apps_lookup"]
            self.custom_fields_lookup = cache["custom_fields_lookup"]
            self.lb_xml_path = cache["lb_xml_path"]
            self.current_platform = platform_id
            logger.debug(f"Loaded XML for platform '{platform_id}' from cache")
            return self.lb_xml_path

        self.lb_xml_path = xml_path
        if not Path(self.lb_xml_path).exists():
            logger.debug(f"XML file not found: {self.lb_xml_path}")

            # Reset state
            self.root = None
            self.games_by_id = {}
            self.games_lookup = {}
            self.addl_apps_lookup = {}
            self.custom_fields_lookup = {}
            raise FileNotFoundError(f"XML file not found: {self.lb_xml_path}")

        try:
            self.tree = ET.parse(self.lb_xml_path)
            self.root = self.tree.getroot()
            self.load_platform_data()

            # Cache the loaded state
            self.xml_cache[platform_id] = {
                "tree": self.tree,
                "root": self.root,
                "games_by_id": self.games_by_id,
                "games_lookup": self.games_lookup,
                "addl_apps_lookup": self.addl_apps_lookup,
                "custom_fields_lookup": self.custom_fields_lookup,
                "lb_xml_path": self.lb_xml_path,
            }
            self.current_platform = platform_id
            return self.lb_xml_path
        except ET.ParseError as e:
            logger.error(f"Error parsing XML {self.lb_xml_path}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error loading XML {self.lb_xml_path}: {e}")
            raise

    def load_platform_data(self) -> None:
        """
        Parse all Game, AdditionalApplication, and CustomField elements from the
        currently loaded XML root into memory dictionaries for efficient lookup.
        """
        self.games_by_id = {}
        self.games_lookup = {}
        self.addl_apps_lookup = {}
        self.custom_fields_lookup = {}

        if self.root is None or len(self.root) == 0:
            logger.debug("XML root is empty. Skipping parsing.")
            return

        # 1. Load game elements
        for element in self.root.findall("Game"):
            game_id = self._get_element_text(element, "ID")
            title = self._get_element_text(element, "Title")

            if game_id and title:
                # ID lookup
                self.games_by_id[game_id] = element

                # Game Name + Source lookup
                source = self._get_element_text(element, "Source")

                clean_title = self._clean_title(title)
                self.games_lookup[(clean_title, source)] = element

        # 2. Load AdditionalApplication elements
        for element in self.root.findall("AdditionalApplication"):
            game_id = self._get_element_text(element, "GameID")
            app_name = self._get_element_text(element, "Name")

            if game_id and app_name:
                self.addl_apps_lookup[(game_id, app_name)] = element

        # 3. Load CustomField elements
        for element in self.root.findall("CustomField"):
            game_id = self._get_element_text(element, "GameID")
            field_name = self._get_element_text(element, "Name")

            if game_id and field_name:
                self.custom_fields_lookup[(game_id, field_name)] = element

    def get_game(self, game_name: str | None, source_name: str | None) -> ET.Element | None:
        """
        Find a game element by name and source.
        Args:
            game_name: Game name.
            source_name: Source name (e.g. 'Steam', 'GOG.com').
        Returns:
            The matching Game element or None.
        """
        clean_name = self._clean_title(game_name)
        return self.games_lookup.get((clean_name, source_name))

    def add_game(
        self,
        game_name: str | None,
        source_name: str | None,
        game_data: dict[str, Any],
        lb_game_id: str | None = None,
    ) -> ET.Element:
        """
        Add a new Game element.
        Args:
            game_name: The name/title of the game.
            source_name: The source name (e.g. 'Steam').
            game_data: Dictionary of game data fields.
            lb_game_id: The LaunchBox Game ID. Generated if not provided.
        Returns:
            The newly created Game element.
        Raises:
            ValueError: If the game already exists.
        """
        if source_name is None:
            source_name = ""

        # Check for existence
        if lb_game_id and lb_game_id in self.games_by_id:
            raise ValueError(f"Game with ID {lb_game_id} already exists.")

        if self.get_game(game_name, source_name) is not None:
            raise ValueError(f"Game '{game_name}' with source '{source_name}' already exists.")

        # Generate ID if not provided
        if not lb_game_id:
            logger.info(f"Generating ID for game '{game_name}'")
            lb_game_id = str(uuid.uuid4())

        logger.info(f"Adding game '{game_name}' (ID: {lb_game_id})")
        game_el = self._add_game_el(lb_game_id, game_name)

        # Initial field population
        self._update_element(game_el, game_data, self.LAUNCHBOX_GAME_ELEMENT_FIELD_MAP)

        # Update indexes
        self._update_lookup(game_name, source_name, game_el)
        self.games_by_id[lb_game_id] = game_el

        return game_el

    def update_game(self, game_el: ET.Element, game_data: dict[str, Any]) -> ET.Element:
        """
        Update an existing Game element.
        Args:
            game_el: The Game element to update.
            game_data: Dictionary of game data fields to update.
        Returns:
            The updated Game element.
        """
        old_game_name = self._get_element_text(game_el, "Title")
        old_source_name = self._get_element_text(game_el, "Source")

        # Update element
        logger.info(f"Updating game '{old_game_name}'")
        self._update_element(
            game_el,
            game_data,
            self.LAUNCHBOX_GAME_ELEMENT_FIELD_MAP,
            update_modified_date=True,
        )

        new_game_name = self._get_element_text(game_el, "Title")
        new_source_name = self._get_element_text(game_el, "Source")

        # Update indexes
        if old_game_name != new_game_name or old_source_name != new_source_name:
            self._update_lookup(old_game_name, old_source_name, game_el=None)
            self._update_lookup(new_game_name, new_source_name, game_el=game_el)

        return game_el

    def delete_game(self, lb_game_id: str) -> bool:
        """
        Delete a Game element and clean up indexes.
        Args:
            lb_game_id: The LaunchBox Game ID to delete.
        Returns:
            True if deleted, False if not found.
        """
        game_el = self.games_by_id.get(lb_game_id)
        if game_el is None:
            logger.warning(f"Attempted to delete non-existent game ID: {lb_game_id}")
            return False

        # Remove from XML Tree
        try:
            self.root.remove(game_el)
        except ValueError:
            logger.error(f"Game element ID {lb_game_id} found in index but not in XML root.")
            return False

        # Update indexes
        del self.games_by_id[lb_game_id]

        game_name = self._get_element_text(game_el, "Title")
        source_name = self._get_element_text(game_el, "Source")
        self._update_lookup(game_name, source_name, game_el=None)

        logger.info(f"Deleted game '{game_name}' (ID: {lb_game_id})")
        return True

    def add_or_update_addl_app(self, lb_game_id: str, app_name: str, app_data: dict[str, Any]) -> ET.Element:
        """
        Add or update an Additional Application element.
        Args:
            lb_game_id: The ID of the parent game.
            app_name: The name of the additional application.
            app_data: Dictionary of app data fields to update.
        Returns:
            The updated or newly created AdditionalApplication element.
        """
        # Find existing additional app or create new one
        addl_app_el = self.addl_apps_lookup.get((lb_game_id, app_name))

        if addl_app_el is None:
            logger.info(f"Adding additional app '{app_name}' for Game ID '{lb_game_id}'")
            addl_app_el = self._add_addl_app(lb_game_id, app_name)
            self.addl_apps_lookup[(lb_game_id, app_name)] = addl_app_el
        else:
            logger.info(f"Updating existing additional app '{app_name}' for Game ID '{lb_game_id}'")

        # Update additional app element
        self._update_element(
            addl_app_el,
            app_data,
            self.LAUNCHBOX_ADDL_APP_ELEMENT_FIELD_MAP,
            update_modified_date=False,
        )

        return addl_app_el

    def add_or_update_custom_field(self, lb_game_id: str, field_name: str, field_value: str) -> ET.Element:
        """
        Add or update a Custom Field element.
        Args:
            lb_game_id: The ID of the parent game.
            field_name: The name of the custom field.
            field_value: The value of the custom field.
        Returns:
            The updated or newly created CustomField element.
        """
        # Find existing custom field or create new one
        custom_field_el = self.custom_fields_lookup.get((lb_game_id, field_name))

        if custom_field_el is None:
            logger.info(f"Adding custom field '{field_name}' for Game ID '{lb_game_id}'")
            custom_field_el = self._add_custom_field(lb_game_id, field_name, field_value)
            self.custom_fields_lookup[(lb_game_id, field_name)] = custom_field_el
        else:
            logger.info(f"Updating custom field '{field_name}' for Game ID '{lb_game_id}'")

        # Update custom field element
        self._update_element(
            custom_field_el,
            {"value": field_value},
            self.LAUNCHBOX_CUSTOM_FIELD_ELEMENT_FIELD_MAP,
            update_modified_date=False,
        )
        return custom_field_el

    def save_xml(self, platform_id: str | None = None) -> None:
        """
        Save the XML file with indentation.
        Args:
            platform_id: The platform ID to save. Defaults to the current active platform.
        """
        if platform_id is None:
            platform_id = self.current_platform

        if not platform_id:
            logger.error("No platform specified or active. Cannot save.")
            return

        cache = self.xml_cache.get(platform_id)
        if cache:
            tree = cache["tree"]
            xml_path = cache["lb_xml_path"]
        else:
            tree = self.tree
            xml_path = self.lb_xml_path

        if tree is None or not xml_path:
            logger.error(f"No XML tree loaded/cached for platform '{platform_id}'. Cannot save.")
            return

        target_path = Path(xml_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: Path | None = None
        try:
            if hasattr(ET, "indent"):
                ET.indent(tree, space="  ", level=0)
            if target_path.exists():
                backup_path = target_path.with_name(f"{target_path.name}.bak")
                shutil.copy2(target_path, backup_path)
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=target_path.parent,
                prefix=f".{target_path.stem}.",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                tree.write(tmp_file, encoding="utf-8", xml_declaration=True)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, target_path)
            tmp_path = None
            logger.info(f"Saved Platform XML: {target_path}")
        except Exception as e:
            if tmp_path is not None:
                with contextlib.suppress(OSError):
                    tmp_path.unlink()
            logger.error(f"Failed to save XML for platform '{platform_id}': {e}")
            raise

    def save_all_xmls(self) -> None:
        """Save all loaded or cached XML platforms to disk."""
        for platform_id in list(self.xml_cache.keys()):
            self.save_xml(platform_id)

    def get_media_data(self, source_name: str, categorize: bool = False) -> dict[tuple[str, str], list[str]]:
        """
        Get media file paths for games from a specific source.
        Args:
            source_name: The source name to filter by.
            categorize: Whether to categorize media by type (background, cover, etc). Defaults to False.
        Returns:
            Media lookup dictionary mapping (game_id, type) to list of file paths.
        """
        media_lookup: dict[tuple[str, str], list[str]] = {}

        if self.root is None or len(self.root) == 0:
            logger.debug("XML root is empty. Skipping parsing.")
            return media_lookup

        image_category_reverse_map: dict[str, str] | None = None
        video_category_reverse_map: dict[str, str] | None = None
        if categorize:
            image_category_reverse_map = {}
            for (
                category_key,
                folder_names,
            ) in self.LAUNCHBOX_IMAGE_FOLDER_CATEGORY_MAP.items():
                for folder_name in folder_names:
                    image_category_reverse_map[folder_name] = category_key

            video_category_reverse_map = {}
            for (
                category_key,
                folder_names,
            ) in self.LAUNCHBOX_VIDEO_FOLDER_CATEGORY_MAP.items():
                for folder_name in folder_names:
                    video_category_reverse_map[folder_name] = category_key

        # 1. Group games by platform
        games_by_platform: dict[str, list[tuple[str, str]]] = {}
        for element in self.root.findall("Game"):
            source_el = element.find("Source")
            if source_el is None or source_el.text != source_name:
                continue

            game_id = self._get_element_text(element, "ID")
            title = self._get_element_text(element, "Title")
            platform_name = self._get_element_text(element, "Platform")
            if game_id and title and platform_name:
                games_by_platform.setdefault(platform_name, []).append((game_id, title))

        # 2. For each platform, index all files
        for platform_name, games in games_by_platform.items():
            logger.info(f"Building media file index for platform '{platform_name}'...")

            media_files_index: dict[str, list[Path]] = {}

            _index_directory(
                Path(self.lb_media_dir) / platform_name,
                self.LAUNCHBOX_IMAGE_FOLDER_MAP,
                media_files_index,
            )
            _index_directory(
                Path(self.lb_root_dir) / "Videos" / platform_name,
                self.LAUNCHBOX_VIDEO_FOLDER_PRIMARY_MAP,
                media_files_index,
            )

            # Match games in-memory against indexed files
            for game_id, title in games:
                cleaned_name = title
                for char in self.LAUNCHBOX_ILLEGAL_MEDIA_CHARS:
                    cleaned_name = cleaned_name.replace(char, "_")
                cleaned_name = cleaned_name.rstrip(". ")

                patterns = {game_id}
                if cleaned_name:
                    patterns.add(cleaned_name)

                _find_matches(
                    self.LAUNCHBOX_IMAGE_FOLDER_MAP,
                    media_lookup,
                    media_files_index,
                    patterns,
                    game_id,
                    category_reverse_map=image_category_reverse_map,
                )
                _find_matches(
                    self.LAUNCHBOX_VIDEO_FOLDER_PRIMARY_MAP,
                    media_lookup,
                    media_files_index,
                    patterns,
                    game_id,
                    category_reverse_map=video_category_reverse_map,
                )

        return media_lookup

    @staticmethod
    def _check_lb_running() -> bool:
        """
        Check if LaunchBox or BigBox is currently running.
        Returns:
            True if LaunchBox or BigBox is running, False otherwise.
        """
        if sys.platform != "win32":
            return False
        try:
            # Check for LaunchBox
            result_lb = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq LaunchBox.exe"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if "launchbox.exe" in result_lb.stdout.lower():
                return True

            # Check for BigBox
            result_bb = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq BigBox.exe"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return "bigbox.exe" in result_bb.stdout.lower()
        except Exception as e:
            logger.error(f"Error: Could not check for LaunchBox processes: {e}")
            return False

    @staticmethod
    def _clean_title(title: str | None) -> str:
        """
        Clean a game title by removing special symbols and illegal characters.
        Args:
            title: The game title to clean.
        Returns:
            The cleaned, lowercase game title.
        """
        if not title:
            return ""

        # 1. Normalize Unicode (NFC)
        filename = unicodedata.normalize("NFC", title)

        # 2. Define illegal characters for Windows/Linux/macOS
        illegal_chars = r'[<>:"/\\|?*\x00]'
        filename = re.sub(illegal_chars, "", filename)

        # 3. Handle Unicode Categories
        # C = Control/Format, S = Symbols (Emojis/Dingbats)
        ignore_cats = {"C", "S"}
        filename = "".join(c for c in filename if unicodedata.category(c)[0] not in ignore_cats)

        # 4. Remove trailing dots and spaces
        filename = filename.strip().rstrip(". ")

        # 5. Lowercase and collapse spaces
        return " ".join(filename.split()).lower()

    def _update_lookup(self, game_name: str | None, source_name: str | None, game_el: ET.Element | None = None) -> None:
        """
        Update or remove the game from the lookup index.
        Args:
            game_name: The game name.
            source_name: The source name.
            game_el: The Game element. If None, removes the entry.
        """
        s_key = source_name if source_name else ""
        clean_name = self._clean_title(game_name)

        if game_el is None:
            if clean_name and (clean_name, s_key) in self.games_lookup:
                del self.games_lookup[(clean_name, s_key)]
        else:
            self.games_lookup[(clean_name, s_key)] = game_el

    def _add_game_el(self, lb_game_id: str, game_name: str | None) -> ET.Element:
        """
        Create a new Game element with default values.
        Args:
            lb_game_id: The new Game ID.
            game_name: The new Game Title.
        Returns:
            The newly created Game element.
        """
        game_el = ET.SubElement(self.root, "Game")

        defaults = {
            "ID": lb_game_id,
            "Title": game_name,
            "Platform": None,
            "Source": None,
            "RootFolder": None,
            "ApplicationPath": None,
            "CommandLine": None,
            "Installed": None,
            "Favorite": None,
            "DateAdded": datetime.now().isoformat(),
            "DateModified": datetime.now().isoformat(),
            "ConfigurationCommandLine": None,
            "ConfigurationPath": None,
            "DosBoxConfigurationPath": None,
            "CustomDosBoxVersionPath": None,
            "Emulator": None,
            "ManualPath": None,
            "MusicPath": None,
            "VideoPath": None,
            "ThemeVideoPath": None,
            "VideoUrl": None,
            "WikipediaURL": None,
            "Completed": "false",
            "Portable": "false",
            "Hide": "false",
            "Broken": "false",
            "ScummVMAspectCorrection": "false",
            "ScummVMFullscreen": "false",
            "UseDosBox": "false",
            "UseScummVM": "false",
            "MissingVideo": "true",
            "MissingBoxFrontImage": "true",
            "MissingScreenshotImage": "true",
            "MissingMarqueeImage": "false",
            "MissingClearLogoImage": "true",
            "MissingBackgroundImage": "true",
            "MissingBox3dImage": "true",
            "MissingCartImage": "true",
            "MissingCart3dImage": "true",
            "MissingManual": "true",
            "MissingBannerImage": "false",
            "MissingMusic": "true",
            "UseStartupScreen": "false",
            "HideAllNonExclusiveFullscreenWindows": "false",
            "HideMouseCursorInGame": "false",
            "DisableShutdownScreen": "false",
            "AggressiveWindowHiding": "false",
            "OverrideDefaultStartupScreenSettings": "false",
            "UsePauseScreen": "false",
            "OverrideDefaultPauseScreenSettings": "false",
            "SuspendProcessOnPause": "false",
            "ForcefulPauseScreenActivation": "false",
            "RetroAchievementsBeatenSoftcore": "false",
            "RetroAchievementsBeatenHardcore": "false",
            "HasCloudSynced": "false",
            "StarRatingFloat": "0",
            "StarRating": "0",
            "CommunityStarRating": "0",
            "CommunityStarRatingTotalVotes": "0",
            "PlayCount": "0",
            "PlayTime": "0",
            "StartupLoadDelay": "0",
            "Developer": None,
            "Notes": None,
            "Publisher": None,
            "Rating": None,
            "SortTitle": None,
            "Status": None,
            "Version": None,
            "Series": None,
            "PlayMode": None,
            "Region": None,
            "Genre": None,
            "ReleaseType": None,
            "Progress": None,
            "MaxPlayers": None,
        }
        for tag, val in defaults.items():
            child = ET.SubElement(game_el, tag)
            child.text = val
            if val is not None:
                child.text = val

        return game_el

    def _add_addl_app(self, lb_game_id: str, app_name: str) -> ET.Element:
        """
        Create a new Additional Application element with default values.
        Args:
            lb_game_id: The parent Game ID.
            app_name: The Additional Application name.
        Returns:
            The newly created AdditionalApplication element.
        """
        addl_app_el = ET.SubElement(self.root, "AdditionalApplication")

        defaults = {
            "Id": str(uuid.uuid4()),
            "GameID": lb_game_id,
            "Name": app_name,
            "PlayCount": "0",
            "PlayTime": "0",
            "UseDosBox": "false",
            "UseEmulator": "false",
            "WaitForExit": "false",
            "SideA": "false",
            "SideB": "false",
            "Priority": "0",
            "HasCloudSynced": "false",
            "AutoRunBefore": "false",
            "AutoRunAfter": "false",
        }
        for tag, val in defaults.items():
            child = ET.SubElement(addl_app_el, tag)
            if val is not None:
                child.text = val

        return addl_app_el

    def _add_custom_field(self, lb_game_id: str, name: str, value: str) -> ET.Element:
        """
        Create a new CustomField element.
        Args:
            lb_game_id: The parent Game ID.
            name: The Custom Field name.
            value: The Custom Field value.
        Returns:
            The newly created CustomField element.
        """
        custom_field_el = ET.SubElement(self.root, "CustomField")

        defaults = {"GameID": lb_game_id, "Name": name, "Value": value}
        for tag, val in defaults.items():
            child = ET.SubElement(custom_field_el, tag)
            if val is not None:
                child.text = val

        return custom_field_el

    def _update_element(
        self,
        element: ET.Element,
        data: dict[str, Any],
        field_map: dict[str, str],
        update_modified_date: bool = False,
    ) -> None:
        """
        Map data keys to XML tags and update child element values, optionally
        refreshing the DateModified tag when a value changes.

        Args:
            element: The parent XML element to update.
            data: Dictionary of data to update from.
            field_map: Mapping of data keys to XML tags.
            update_modified_date: Whether to update DateModified. Defaults to False.
        """
        is_modified = False
        updates: dict[str, Any] = {}

        # 1. Map internal keys (from data) to XML tags (using field_map)
        for internal_key, xml_tag in field_map.items():
            value = data.get(internal_key)
            if value is not None:
                updates[xml_tag] = value

        # 2. Perform the actual XML update
        for tag, value in updates.items():
            if value is None:
                continue

            if isinstance(value, bool):
                value = str(value).lower()

            child = element.find(tag)
            if child is None:
                child = ET.SubElement(element, tag)

            if child.text != str(value):
                child.text = str(value)
                is_modified = True

        # 3. Handle DateModified update
        if update_modified_date and is_modified:
            dm = element.find("DateModified")
            if dm is None:
                dm = ET.SubElement(element, "DateModified")
            dm.text = datetime.now().isoformat()

    def _get_element_text(self, parent_el: ET.Element | None, tag_name: str) -> str | None:
        """Return the text content of a child element by tag name, or None."""
        if parent_el is None:
            return None
        child_el = parent_el.find(tag_name)
        return child_el.text if child_el is not None else None


def _index_directory(
    base_dir: Path,
    folder_map: dict[str, str],
    media_files_index: dict[str, list[Path]],
) -> None:
    """Index the files of each mapped media folder under a base directory."""
    for folder_name in folder_map.values():
        media_dir = base_dir / folder_name
        if not media_dir.exists():
            continue
        files = [f for f in media_dir.rglob("*") if f.is_file()]
        if files:
            media_files_index[folder_name] = files


def _find_matches(
    folder_map: dict[str, str],
    media_lookup: dict[tuple[str, str], list[str]],
    media_files_index: dict[str, list[Path]],
    patterns: set[str],
    game_id: str,
    category_reverse_map: dict[str, str] | None = None,
) -> None:
    """Record media file matches for a game against the indexed folder contents."""
    for media_type_simple, folder_name in folder_map.items():
        if category_reverse_map is not None:
            media_key = category_reverse_map.get(folder_name)
            if not media_key:
                continue
        else:
            media_key = media_type_simple

        files = media_files_index.get(folder_name)
        if not files:
            continue

        for file_path in files:
            filename = file_path.name
            for pattern in patterns:
                if pattern and filename.startswith(pattern):
                    key = (game_id, media_key)
                    media_lookup.setdefault(key, []).append(str(file_path))
                    break
