from typing import Optional

from shared_logging import get_logger

from composition_root.startup.startup_errors import StartupError
from engine.application.assembly.pack_assembler import PackAssembler
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
from engine.domain.base_objects.pack.value_objects.pack_name import DEFAULT_PACK

logger = get_logger(__name__)


# Used by: `create_app()`; the tests also use it.
# Path: composition_root/containers/service_container.py
# Used for: What the assembly of the packs found, said at start (ADR-025): every problem under its key (`packs/<pack>/<kind>/<name>`, with a count and never the
# text, as `StartupReport` does), and what was loaded.
class PackStartupReport:
    """What the assembly of the packs found, said at start (ADR-025): every problem under its key (`packs/<pack>/<kind>/<name>`, with a count and never the text, as
    `StartupReport` does), and what was loaded. The service does not start when there is a packs folder and any pack has a problem, or the pack `default` cannot run."""

    _packs: Optional[PackAssembler]
    _packed: Optional[PackedAssembly]

    def __init__(self, packs: Optional[PackAssembler]) -> None:
        self._packs = packs
        self._packed = None

    def check(self) -> Optional[PackedAssembly]:
        """Assembles the packs when there is a packs folder, says what was found and raises `StartupError` when they cannot serve; gives the assembly when they can. With no packs
        folder (the old layout, while the epic T-15 moves the files) or no pack assembler, it does nothing and gives None."""
        if self._packs is None or not self._packs.in_use():
            return None
        self._packed = self._packs.assemble()
        for key in sorted(self._packed.problems):
            logger.error(
                "Pack problem, run scripts/check_agent.py for the details",
                file=key,
            )
        logger.info(
            "Packs loaded",
            packs=len(self._packed.assemblies),
            profiles_ready=len(self._packed.public_profiles()),
            problems=len(self._packed.problems),
        )
        if not self._packed.is_usable():
            keys = sorted(self._packed.problems)
            raise StartupError(
                f"The service cannot start: a pack is broken or the pack {DEFAULT_PACK!r} cannot run. Problems: {', '.join(keys) or 'none named'}. "
                f"Run scripts/check_agent.py to see why."
            )
        return self._packed
