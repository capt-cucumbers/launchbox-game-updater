from launchbox_game_updater.core import config

# --- Platform ---


def get_platform_name(platform_id: str) -> str | None:
    """Return the display name for a platform ID (e.g. 'windows' -> 'Windows')."""
    return config.settings.launchbox_platform_names.get(platform_id)


def get_platform_id(platform_name: str) -> str | None:
    """Return the platform ID for a display name (e.g. 'Windows' -> 'windows')."""
    for p_id, p_name in config.settings.launchbox_platform_names.items():
        if p_name.lower() == platform_name.lower():
            return p_id
    return None


# --- Source ---


def get_source_name(source_id: str) -> str | None:
    """Return the display name for a source ID (e.g. 'local' -> 'Local')."""
    return config.settings.launchbox_source_names.get(source_id)


def get_source_id(source_name: str) -> str | None:
    """Return the source ID for a display name (e.g. 'Local' -> 'local')."""
    for s_id, s_name in config.settings.launchbox_source_names.items():
        if s_name.lower() == source_name.lower():
            return s_id
    return None


# --- Manifest ---


def get_manifest_name(manifest_id: str) -> str | None:
    """Return the display name for a manifest ID (e.g. 'windows.local' -> 'Windows - Local')."""
    return config.MANIFEST_NAMES.get(manifest_id)


def get_manifest_id(manifest_name: str) -> str | None:
    """Return the manifest ID for a display name (e.g. 'Windows - Local' -> 'windows.local')."""
    for m_id, m_name in config.MANIFEST_NAMES.items():
        if m_name.lower() == manifest_name.lower():
            return m_id
    return None
