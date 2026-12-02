from pathlib import Path

from textual.app import App

from launchbox_game_updater.ui.screens.screens import SelectManifestScreen


class GameUpdaterApp(App):
    """Textual TUI application for the LaunchBox Game Updater."""

    TITLE = "LAUNCHBOX GAME UPDATER"
    ENABLE_COMMAND_PALETTE = True
    CSS_PATH = str(Path(__file__).parent / "style.tcss")

    def on_mount(self) -> None:
        self.theme = "textual-dark"
        self.push_screen(SelectManifestScreen())
