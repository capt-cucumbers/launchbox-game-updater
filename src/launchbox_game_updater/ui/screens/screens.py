import logging
from collections.abc import Iterable
from typing import ClassVar

from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

from launchbox_game_updater import tasks
from launchbox_game_updater.core import config
from launchbox_game_updater.models import ManifestConfig
from launchbox_game_updater.ui.screens.base import BaseOptionListScreen
from launchbox_game_updater.ui.screens.common import ProgressLogScreen
from launchbox_game_updater.ui.widgets import clean_option_prompt

logger = logging.getLogger(__name__)

BULK_ALL_ID = "__bulk_all__"


class SelectManifestScreen(BaseOptionListScreen):
    """Screen 1: Select a manifest to process, or bulk process all."""

    nav_label: str = "HOME"

    BINDINGS: ClassVar[list[Binding]] = [
        Binding("q", "quit", "Exit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.sub_title = "LaunchBox Game Updater"

    def compose_body(self) -> Iterable[Widget]:
        yield Static(id="summary")
        yield OptionList(id="options_list")

    def on_mount(self) -> None:
        super().on_mount()
        self.update_summary()

    def on_screen_resume(self) -> None:
        super().on_screen_resume()
        self.update_summary()

    def action_quit(self) -> None:
        self.app.exit()

    def update_summary(self) -> None:
        """Refresh the configured manifest count shown in the summary."""
        total = len(config.MANIFEST_NAMES)
        summary = (
            f"[$text]LaunchBox Game Updater[/] - [$warning]Select a manifest target to process:[/]\n"
            f"[$text]Configured Manifests:[/] [dim]{total} manifests available[/dim]"
        )
        self.query_one("#summary", Static).update(summary)

    def get_options(self) -> list[Option | None]:
        """Return the manifest options to render in the option list."""
        opts: list[Option | None] = []
        for m_id, m_name in sorted(config.MANIFEST_NAMES.items()):
            opts.append(
                Option(
                    f"[bold $text]>  {m_name.upper()}[/]\n"
                    f"   [dim]Process and update {m_name} platform games and media in LaunchBox[/dim]",
                    id=m_id,
                )
            )
            opts.append(None)
        opts.append(
            Option(
                "[bold $text]▶  BULK PROCESS ALL MANIFESTS[/]\n"
                "   [dim]Batch update games and media across all configured manifests[/dim]",
                id=BULK_ALL_ID,
            )
        )
        opts.append(None)
        opts.append(
            Option(
                "[$error]✕  EXIT[/]\n   [dim]Exit LaunchBox Game Updater[/dim]",
                id="opt_exit",
            )
        )
        return opts

    def on_option_selected(self, option_id: str | None, option_prompt: str) -> None:
        if option_id == "opt_exit":
            self.app.exit()
            return
        if option_id == BULK_ALL_ID:
            manifest_configs = config.MANIFEST_PATHS
            label = "All Manifests"
        elif option_id:
            manifest_configs = {option_id: config.MANIFEST_PATHS[option_id]}
            label = clean_option_prompt(option_prompt)
        else:
            return

        self.app.push_screen(SelectActionScreen(manifest_configs, label))


class SelectActionScreen(BaseOptionListScreen):
    """Screen 2: Select the action to perform on the selected manifest(s)."""

    nav_label: str = "ACTION"

    def __init__(self, manifest_configs: dict[str, ManifestConfig], manifest_label: str) -> None:
        super().__init__()
        self.manifest_configs = manifest_configs
        self.manifest_label = manifest_label
        self.sub_title = f"Actions ({manifest_label})"

    def compose_body(self) -> Iterable[Widget]:
        summary_text = f"[$text]{self.sub_title}[/] - [$warning]Select an update operation to execute:[/]"
        yield Static(summary_text, id="summary")
        yield OptionList(id="options_list")

    def get_options(self) -> list[Option | None]:
        """Return the action options to render in the option list."""
        return [
            Option(
                "[bold $text]▶  UPDATE GAMES & MEDIA[/]\n"
                "   [dim]Import metadata, executable paths, and synchronize local media assets[/dim]",
                id="opt_both",
            ),
            None,
            Option(
                "[bold $text]▶  UPDATE GAMES ONLY[/]\n"
                "   [dim]Synchronize game titles, platforms, and application configurations[/dim]",
                id="opt_game",
            ),
            None,
            Option(
                "[bold $text]▶  UPDATE MEDIA ONLY[/]\n"
                "   [dim]Copy local box art, clear logos, banners, and fanart[/dim]",
                id="opt_media",
            ),
        ]

    def on_option_selected(self, option_id: str | None, option_prompt: str) -> None:
        label = self.manifest_label

        if option_id == "opt_game":
            title = f"Updating Games: {label}"

            def task() -> None:
                tasks.run_update_games_task(self.manifest_configs)
        elif option_id == "opt_media":
            title = f"Updating Media: {label}"

            def task() -> None:
                tasks.run_media_update_task(self.manifest_configs)
        elif option_id == "opt_both":
            title = f"Updating Games & Media: {label}"

            def task() -> None:
                tasks.run_update_all_task(self.manifest_configs)
        else:
            return

        self.app.push_screen(ProgressLogScreen(title, task))
