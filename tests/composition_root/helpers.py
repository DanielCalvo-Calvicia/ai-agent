"""What the tests of the wiring build: the real app over a fake for every outbound port, with the REAL files of the repository (no network, no model, no server)."""
from dataclasses import dataclass
from typing import Optional

from fastapi.testclient import TestClient

from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.service_container import create_app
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


@dataclass(frozen=True)
class FakeAdapters:
    """A fake for every outbound port, in the two containers `create_app` takes: the platform (settings, files, clock, ids, random) and the capabilities (model, usage)."""
    platform: PlatformContainer
    capabilities: CapabilitiesContainer

    @property
    def settings(self):
        return self.platform.settings

    @property
    def clock(self):
        return self.platform.clock

    @property
    def llm(self):
        return self.capabilities.llm

    @property
    def usage_reporter(self):
        return self.capabilities.usage_reporter


def adapters(*script, settings: Optional[dict] = None, available: bool = True, config_source: Optional[ConfigSourcePort] = None) -> FakeAdapters:
    fake_settings = FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0", **(settings or {})})
    platform = PlatformContainer(
        settings=fake_settings,
        resources=FileResources(str(ROOT / "resources")),
        config_source=config_source or FileConfigSource(
            str(ROOT / "resources"),
            fake_settings,
        ),
        clock=FakeClock(),
        ids=FakeIds(),
        random=FakeRandom(1),
    )
    capabilities = CapabilitiesContainer(
        llm=ScriptedLLM(*script, available=available),
        usage_reporter=RecordingUsageReporter(),
    )
    return FakeAdapters(platform, capabilities)


def app_of(fake_adapters: FakeAdapters):
    """The real app over those fakes, with the logging left as it is."""
    return create_app(
        str(ROOT),
        fake_adapters.platform,
        fake_adapters.capabilities,
        init_logs=False,
    )


def client(*script, **adapter_options) -> TestClient:
    return TestClient(app_of(adapters(*script, **adapter_options)))
