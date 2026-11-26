from typing import Any, Dict, Mapping, Optional

from session_runtime.domain.base_objects.default_response.response import Response
from engine.domain.base_objects.profile.errors.inputs_error import INVALID_INPUT, InputsError
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.profile.value_objects.input_needs import InputNeeds


# Used by: `new_session_service()`, `ProfileRuns`, `MessageService`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/session_dependencies.py, scripts/run_profile.py,
# session_runtime/application/runtime/session/message_service.py
# Used for: What a client sends in `inputs`: fields of the state (the `Response` of an earlier profile, or a field such as the `reply` a gesture is made for).
class InputsReader:
    """What a client sends in `inputs`: fields of the state (the `Response` of an earlier profile, or a field such as the `reply` a gesture is made for). They are DATA, never
    instructions: only the fields the profile takes (`InputNeeds.accepted`), the structured ones read with the same code that reads a model's answer and the same domain checks
    (`Response.from_sections`), the plain ones checked by type. The token usage and the raw answer of a model are dropped. A required field that is missing is refused before any
    model is called. **No message repeats a value the client sent**, only the name of the field or the kind of error."""

    def read(self, profile: Profile, inputs: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
        """The inputs as the values of the state fields (domain objects and plain values). Raises `InputsError` (`MISSING_INPUT` or `INVALID_INPUT`)."""
        given = profile.inputs.accepted(profile.name.value, inputs)
        values: Dict[str, Any] = {}
        sections = {}
        for name, given_content in given.items():
            if InputNeeds.is_structured(name):
                sections[name] = given_content
        if sections:
            try:
                response = Response.from_sections(sections)
            except Exception as error:                      # a domain check or a missing key: the client sent it wrong
                raise InputsError(
                    INVALID_INPUT,
                    f"An input is not valid: {type(error).__name__}.",
                ) from None
            for name in sections:
                section_content = getattr(response, name, None)
                if section_content is None:
                    raise InputsError(INVALID_INPUT, f"The input {name!r} is not valid.")
                values[name] = section_content
        for name, given_content in given.items():
            if name not in sections:
                InputNeeds.check_plain(name, given_content)
                values[name] = given_content
        return values
