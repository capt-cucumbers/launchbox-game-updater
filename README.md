# LaunchBox Game Updater

[![CI](https://github.com/capt-cucumbers/launchbox-game-updater/actions/workflows/ci.yml/badge.svg)](https://github.com/capt-cucumbers/launchbox-game-updater/actions/workflows/ci.yml)
[![Python 3.11-3.13](https://img.shields.io/badge/python-3.11--3.13-blue.svg)](https://www.python.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-0078D6.svg)](https://www.microsoft.com/windows)

Imports game metadata, additional apps, and artwork from JSON manifests into LaunchBox platform XMLs and media folders.

## What It Does

- Creates and updates LaunchBox platform XML game records, launch options, custom fields (`Game ID`, `Source ID`, `Platform ID`), and additional applications from v3 JSON manifests.
- Copies covers, logos, backgrounds, banners, and icons into LaunchBox media directories (skipping identical existing files).
- Supports updating a single game directly from JSON piped on stdin (`direct`), alongside batch manifest syncs (`manifest`) and an interactive Textual TUI.
- Filters runs by manifest key, platform, source, or `game_id`, or runs game-only / media-only passes.

---

## Requirements

**Windows only.** Reads and writes Windows LaunchBox XMLs and media folders.

- [Python](https://www.python.org/) 3.11–3.13 (in `PATH` or configured via `.python-path`)
- [Poetry](https://python-poetry.org/) (installed globally)
- LaunchBox installed at `launchbox_root_dir` (close LaunchBox/BigBox before running updates)

## Installation

Run `setup.bat` from the repository root to create `.venv/`, install dependencies, and copy `.dist` config templates:

```powershell
setup.bat
```

Use `setup.bat --dev` to include `pytest` and `ruff`, or `setup.bat --config` to only create missing config files.

### Configuration Templates

| Template | Live File | Purpose |
| :--- | :--- | :--- |
| `config.dist.toml` | `config.toml` | LaunchBox directory and platform/source display-name maps. |
| `manifests.dist.toml` | `manifests.toml` | Registered manifest sources and paths to their JSON files. |

*(No `.env` file is used. `manifest.dist.json` is included as a reference example of the v3 manifest format and is not copied by `setup.bat`.)*

## Configuration

### 1. Application Settings (`config.toml`)

Edit `config.toml` at the repository root to set your LaunchBox directory and platform/source mappings (`config.dist.toml` also maps `exodos`, `exowin3x`, `exowin9x`, `exoappleiigs`, `exoscummvm`, and `exodreamm`):

```toml
[global]
launchbox_root_dir = "C:\\LaunchBox"
launchbox_platform_names = { "windows" = "Windows" }
launchbox_source_names = { "amazon" = "Amazon Games", "depot" = "Depot", "epic" = "Epic Games", "gog" = "GOG.com", "local" = "Local", "steam" = "Steam", "xbox" = "Xbox" }
```

| Key | Default | Purpose |
| :--- | :--- | :--- |
| `launchbox_root_dir` | `C:\LaunchBox` | Root directory of your LaunchBox installation. |
| `launchbox_platform_names` | `{ "windows" = "Windows" }` | Maps manifest `platform_id` keys to LaunchBox XML platform names. |
| `launchbox_source_names` | `{ "amazon" = ..., "xbox" = "Xbox" }` | Maps manifest `source_id` keys (including `exo*` sources) to LaunchBox source names. |

### 2. Manifest Sources (`manifests.toml`)

Register the manifests to read (such as GameBox `data/sources/<source_id>/manifest.json` files):

```toml
[windows.local]
manifest_name = "Windows - Local"
manifest_path = "manifest.dist.json"
```

---

## Usage

Run commands through `run.bat <command>` or open the TUI with `tui.bat`:

### Interactive TUI

```powershell
.\tui.bat
```

### CLI Commands

```powershell
# Update both XML records and media across all manifests
.\run.bat manifest

# Update LaunchBox XML records only
.\run.bat manifest --update-game

# Update media only for one manifest entry
.\run.bat manifest --update-media --manifest-id windows.local

# Filter by platform, source, and game ID
.\run.bat manifest --platform-id windows --source-id local --game-id 12345

# Update a single game from JSON on stdin
.\run.bat direct < game.json
```

## CLI Reference

### `manifest`

| Option | Description |
| :--- | :--- |
| `manifest` | Sync games from configured manifest files (also the default mode if omitted). |
| `-m, --manifest-id <id>` | Process only one registered manifest key (e.g., `windows.local`). |
| `-g, --game-id <id>` | Process only the matching `game_id`. |
| `-p, --platform-id <id>` | Filter by platform ID (e.g., `windows`). |
| `-s, --source-id <id>` | Filter by source ID (e.g., `local`). |
| `--update-game` | Update LaunchBox platform XML records only. |
| `--update-media` | Copy/update LaunchBox media files only. |
| `-v, --verbose` | Enable debug logging. |

### `direct`

| Option | Description |
| :--- | :--- |
| `direct` | Read a single game JSON payload from stdin. |
| `--update-game` | Update LaunchBox platform XML records only. |
| `--update-media` | Copy/update LaunchBox media files only. |
| `-v, --verbose` | Enable debug logging. |

*(If neither `--update-game` nor `--update-media` is passed, both run.)*

## Related Projects

- **[`launchbox-manifestsync-plugin`](https://github.com/capt-cucumbers/launchbox-manifestsync-plugin)** — **Manifest Sync Plugin (LaunchBox)** in-app plugin that syncs the same v3 manifest files from inside LaunchBox.
- **[`launchbox-gameboxsync-plugin`](https://github.com/capt-cucumbers/launchbox-gameboxsync-plugin)** — **GameBox Sync Plugin (LaunchBox)** companion plugin that syncs game manifest data directly over GameBox's HTTP API.
- **[`game-box`](https://github.com/capt-cucumbers/game-box)** — Desktop/web library manager that builds source manifests across stores and can trigger this updater.
- **[`exo-unpacker`](https://github.com/capt-cucumbers/exo-unpacker)** — Unpacks eXo collections into compatible v3 manifests.
