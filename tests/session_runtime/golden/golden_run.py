"""Runs a scenario through the real application (the profile runner over the real files and the scripted model) and records it the way the old golden test did."""
import dataclasses
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, Dict, Optional

from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from engine.application.services.usage.usage_report import UsageReport
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.configuration_container import assemble_configuration
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.session_runtime.services_container import profile_runner
from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.profile.profile import Profile
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from tests.support.assembly import ROOT
from tests.support.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings
from tests.session_runtime.golden.golden_llm import GoldenLLM
from tests.support.flat_resources import RESOURCES_VIEW

FIXED_START = datetime(
    2026,
    1,
    5,
    9,
    0,
    tzinfo=timezone.utc,
)       # "Monday, 2026-01-05, 09:00 (UTC+00:00)": the system prompt carries the date
SERVERS = ["aws_microservice"]                                       # the server of the old MCP_LIST: it offers no tool
MODEL_KEYS = ("models",)


def _without_models(node: Any) -> Any:
    """The profile as the file says it with every choice of models taken out, so each step runs on its own default model (what the chain tests of the old suite ran on)."""
    if isinstance(node, dict):
        kept = {}
        for key, child in node.items():
            if key not in MODEL_KEYS:
                kept[key] = _without_models(child)
        return kept
    return node


def assembly_with_default_models(assembly):
    profiles = {}
    for name, profile in assembly.configuration.profiles.items():
        profiles[name] = Profile.from_dict(
            _without_models(profile.to_dict()),
            name,
        )
    return dataclasses.replace(
        assembly,
        configuration=dataclasses.replace(assembly.configuration, profiles=profiles),
    )


class GoldenRun:
    llm: GoldenLLM
    ids: FakeIds
    assembly: Any
    runner: Any
    metrics: MessageMetrics
    scenario: Dict[str, Any]

    def __init__(self, scenario: Dict[str, Any], real_models: bool) -> None:
        self.llm = GoldenLLM(**scenario["llm"])
        settings = FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.ids = FakeIds()
        platform = PlatformContainer(
            settings=settings,
            resources=FileResources(str(RESOURCES_VIEW)),
            config_source=FileConfigSource(
                str(RESOURCES_VIEW),
                settings,
            ),
            clock=FakeClock(FIXED_START),
            ids=self.ids,
            random=FakeRandom(1),
        )
        capabilities = CapabilitiesContainer(llm=self.llm)
        assembly = assemble_configuration(
            platform,
            new_known_names(),
        )
        self.assembly = assembly
        if not real_models:
            self.assembly = assembly_with_default_models(assembly)
        mcp = SimpleNamespace(
            tools=None,
            server_names=SERVERS,
        )          # no tools port, as the old test: every configured server is named, and the operator is the model
        self.runner = profile_runner(
            platform,
            capabilities,
            self.assembly,
            ContextToolActivity(),
            mcp,
        )
        self.metrics = MessageMetrics(
            self.ids,
            PriceList(),
            log_llm_call,
            UsageReport(None),
        )
        self.metrics.begin_message("trace", "s1", scenario["message"])
        self.scenario = scenario

    def inputs_for(self, profile_name: str, response) -> Dict[str, Any]:
        profile = self.assembly.configuration.profile(profile_name)
        allowed = {field.value for field in profile.inputs.requires} | {field.value for field in profile.inputs.accepts}
        offered = {}
        for key, field_value in response.to_dict().items():
            if key in allowed:
                offered[key] = field_value
        return InputsReader().read(
            profile,
            offered,
        )

    def run(self, names, inputs: Optional[Dict[str, Any]] = None):
        message, speak = self.scenario["message"], self.scenario.get("speak_movements", True)
        values: Dict[str, Any] = inputs or {}
        flow_result = None
        for position, name in enumerate(names):
            flow_result = self.runner.run(name, message, None, None, self.metrics, speak, values)
            if position + 1 < len(names):
                if flow_result.paused is not None or flow_result.state is None:
                    return flow_result
                values = self.inputs_for(
                    names[position + 1],
                    flow_result.as_response(),
                )
        return flow_result

    def summary(self) -> Dict[str, Any]:
        log = self.metrics.request_log
        by_model: Dict[str, Dict[str, int]] = {}
        by_phase: Dict[str, Dict[str, Dict[str, int]]] = {}
        for record in log:
            for target in (
                by_model.setdefault(
                    record.model,
                    {"completion": 0, "prompt": 0, "requests": 0, "total": 0},
                ),
                by_phase.setdefault(
                    record.phase_name,
                    {},
                ).setdefault(
                    record.model,
                    {"completion": 0, "prompt": 0, "requests": 0, "total": 0},
                ),
            ):
                target["completion"] += record.completion_tokens
                target["prompt"] += record.prompt_tokens
                target["requests"] += 1
                target["total"] += record.total_tokens
        totals = self.metrics.totals()
        request_log = []
        for record in log:
            request_log.append({
                "action_id": record.action_id,
                "completion_tokens": record.completion_tokens,
                "model": record.model,
                "phase_id": record.phase_id,
                "phase_name": record.phase_name,
                "prompt_tokens": record.prompt_tokens,
                "total_tokens": record.total_tokens,
            })
        return {
            "by_model": by_model,
            "by_phase": by_phase,
            "request_log": request_log,
            "tool_calls": [call.to_dict() for call in self.metrics.tool_calls],
            "total_completion_tokens": totals.completion,
            "total_prompt_tokens": totals.prompt,
            "total_requests": totals.requests,
            "total_tokens": totals.total,
        }


def run_scenario(scenario: Dict[str, Any]) -> Dict[str, Any]:
    """A scenario of the client's chain: the models of each step are the default ones, as in the old golden file."""
    golden = GoldenRun(scenario, real_models=False)
    flow_result = golden.run(scenario["run"])
    return json.loads(json.dumps({
        "reply": flow_result.reply,
        "calls": golden.llm.calls,
        "metrics": golden.summary(),
    }))


def run_profile_scenario(scenario: Dict[str, Any]) -> Dict[str, Any]:
    """One real profile, with the models it names, run the way the service runs it."""
    golden = GoldenRun(scenario, real_models=True)
    inputs = scenario.get("inputs")
    if "inputs_from" in scenario:
        source = scenario["inputs_from"]
        feeder = GoldenRun(
            {**scenario, "llm": {"overrides": source["overrides"]}},
            real_models=True,
        )
        identified = feeder.runner.run(
            source["profile"],
            scenario["message"],
            None,
            None,
            feeder.metrics,
            True,
            {},
        )
        inputs = feeder.inputs_for(
            scenario["profile"],
            identified.as_response(),
        )
    flow_result = golden.run([scenario["profile"]], inputs)
    return json.loads(json.dumps({
        "reply": flow_result.reply,
        "calls": golden.llm.calls,
        "metrics": golden.summary(),
    }))
