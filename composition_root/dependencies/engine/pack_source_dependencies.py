import os

from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.config.installed_pack_finder import InstalledPackFinder
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource

PACKS_DIR_SETTING = "AI_AGENT_PACKS_DIR"


def new_pack_source(root: str, packs_root: str, settings: SettingsPort) -> PackSourcePort:
    """The packs the agent is made of, read from `packs/` of the project or from the folder `AI_AGENT_PACKS_DIR` names (a relative one is relative to the project), and the packs installed as pip packages (the entry-point group `ai_agent.packs`, T-15.10)."""
    chosen_folder = settings.get(PACKS_DIR_SETTING)
    if chosen_folder:
        packs_folder = os.path.join(
            root,
            chosen_folder,
        )
    else:
        packs_folder = packs_root
    return PackConfigSource(
        packs_folder,
        settings,
        InstalledPackFinder(),
    )
