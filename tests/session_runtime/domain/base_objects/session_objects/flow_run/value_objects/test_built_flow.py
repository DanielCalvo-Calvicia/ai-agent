"""T-10.8: a flow declaration with its steps: the state a message starts with and the result of the flow (`new_state` and `result_builder` of the domain)."""
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.built_flow import BuiltFlow
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.session_objects.movement import Movement
from tests.application.engine.flow.helpers import CONFIG, goal, ok


def _no_state(state):
    return None


def _built(name):
    flow = CONFIG.flows[name]
    return BuiltFlow(
        flow,
        tuple(RunnableStep(step_name, _no_state) for step_name in flow.step_names),
    )


def test_the_name_is_the_name_of_the_flow():
    assert _built("special").name == "special"


def test_a_flow_starts_the_state_its_steps_need_with_the_message_and_a_copy_of_nothing_shared():
    history = [Message.of("user", "hi")]
    assert type(_built("special").new_state(
        "m",
        history,
    )) is FlowState and type(_built("movement").new_state(
        "m",
        history,
    )) is MotionFlowState
    assert type(_built("expression").new_state("m", history)) is ExpressionFlowState
    state = _built("special").new_state("m", history)
    assert state.message == "m" and state.history == history


def test_the_result_of_a_flow_that_answers_is_the_final_text_of_the_state():
    state = FlowState(message="m")
    state.load_from(ok(**goal("The answer.")))
    assert _built("special").build_result(state).reply == "The answer." and _built("conversation").build_result(state).reply == "The answer."


def test_the_identification_flow_says_nothing_it_only_classifies():
    state = FlowState(message="m")
    state.load_from(ok(**goal("not said")))
    assert _built("identification").build_result(state).reply == ""


def test_the_movement_flow_gives_the_movements_and_the_expression_flow_a_gesture():
    motion = MotionFlowState(
        message="m",
        movements=[Movement("left", 90.0, "forward")],
        spoken_reply="Moving.",
    )
    assert _built("movement").build_result(motion).movements == (Movement("left", 90.0, "forward"),)
    expression = ExpressionFlowState(
        message="m",
        movements=[Movement("left", 10.0, "forward")],
    )
    flow_result = _built("expression").build_result(expression)
    assert flow_result.gesture is True and flow_result.reply == "" and len(flow_result.movements) == 1
