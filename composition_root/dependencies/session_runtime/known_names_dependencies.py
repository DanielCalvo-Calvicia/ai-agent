from engine.domain.base_objects.agent_configuration.value_objects.known_names import FUNCTION_SLOTS, KnownNames
from session_runtime.application.runtime.steps.code.helpers.code_steps import code_step_names
from session_runtime.application.runtime.steps.helpers.named_functions import named_function_names


def new_known_names() -> KnownNames:
    """The code steps and the functions of each slot that the runtime can run, read from its own tables: the engine never imports them, it is given these names."""
    functions = {}
    for slot in FUNCTION_SLOTS:
        functions[slot] = named_function_names(slot)
    return KnownNames(
        code_steps=code_step_names(),
        functions=functions,
    )
