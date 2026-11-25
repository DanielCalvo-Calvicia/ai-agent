from composition_root.dependencies.engine.session_runtime_link_dependencies import new_model_call_adapter
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from session_runtime.infrastructure.outbound.engine_link.model_adapter import ModelLinkAdapter


def model_over(llm: LLMOutboundPort) -> ModelLinkAdapter:
    """The runtime's model port over a scripted model of the engine: the request goes through the real mappers and the engine's model door, so the tests of the runtime see what
    the runtime sends and the errors of the model as they came."""
    return ModelLinkAdapter(
        new_model_call_adapter(
            llm,
            None,
        ),
    )
