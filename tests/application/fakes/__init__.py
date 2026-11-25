"""The fakes of the application tests (T-10.3): one for each outbound port, so no test touches a file, a variable, the clock, the network or a model.

They replace the old `step_specs.py`, `flow_files.py` and the patching of `_clock`. Every later task of T-10 uses them."""
from tests.application.fakes.fake_clock import FakeClock
from tests.application.fakes.fake_config_source import FakeConfigSource
from tests.application.fakes.fake_ids import FakeIds
from tests.application.fakes.fake_mcp_tools import FakeMcpTools
from tests.application.fakes.fake_random import FakeRandom
from tests.application.fakes.fake_resources import FakeResources
from tests.application.fakes.fake_settings import FakeSettings
from tests.application.fakes.fake_tool_activity import FakeToolActivity
from tests.application.fakes.model_over import model_over
from tests.application.fakes.repository_config_source import RepositoryConfigSource
from tests.application.fakes.repository_resources import RepositoryResources
from tests.application.fakes.recording_usage_reporter import RecordingUsageReporter
from tests.application.fakes.scripted_llm import ScriptedLLM

__all__ = [
    "FakeClock",
    "FakeConfigSource",
    "FakeIds",
    "FakeMcpTools",
    "FakeRandom",
    "FakeResources",
    "FakeSettings",
    "FakeToolActivity",
    "model_over",
    "RecordingUsageReporter",
    "RepositoryConfigSource",
    "RepositoryResources",
    "ScriptedLLM",
]
