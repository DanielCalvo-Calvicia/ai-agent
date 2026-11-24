"""What the tests of the wiring build: the real app over a fake for every outbound port, with the REAL files of the repository (no network, no model, no server)."""
from typing import Optional

from fastapi.testclient import TestClient

from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from composition_root.create_app import create_app
from composition_root.outbound_adapters import OutboundAdapters
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from tests.application.engine.assembly.helpers import ROOT
from tests.application.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, ScriptedLLM
from tests.application.engine.flow.helpers import EDITED, SAFE, TRIAGE, goal, ok
from tests.application.engine.profile.helpers import NO_ACTIONS
from engine.infrastructure.outbound.config.file_resources import FileResources

PLAIN = [
    ok(**TRIAGE),
    ok(**NO_ACTIONS),
    ok(**SAFE),
    ok(**goal("draft")),
    ok(**EDITED),
]       # what the `default` profile asks a model for one message


class WithoutDefault(FileConfigSource):
    """The real files, but the `default` profile is missing."""

    def load_profiles(self):
        loaded = super().load_profiles()
        loaded.items.pop("default", None)
        return loaded


def adapters(*script, settings: Optional[dict] = None, available: bool = True, config_source: Optional[ConfigSourcePort] = None) -> OutboundAdapters:
    fake_settings = FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0", **(settings or {})})
    return OutboundAdapters(
        settings=fake_settings,
        resources=FileResources(str(ROOT / "resources")),
        config_source=config_source or FileConfigSource(
            str(ROOT / "resources"),
            fake_settings,
        ),
        clock=FakeClock(),
        ids=FakeIds(),
        random=FakeRandom(1),
        llm=ScriptedLLM(*script, available=available),
        usage_reporter=RecordingUsageReporter(),
    )


def client(*script, **adapter_options) -> TestClient:
    return TestClient(create_app(
        str(ROOT),
        adapters(*script, **adapter_options),
        init_logs=False,
    ))
