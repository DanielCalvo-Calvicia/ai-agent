from engine.domain.base_objects._shared.value_objects.text_list import TextList


# Used by: `Action`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py
# Used for: the field `action.required_inputs` of the answer schema the models write.
class RequiredInputs(TextList):
    """schema: action.required_inputs. What the action needs from the user and does not have: at least one item (an action with none has no RequiredInputs)."""
    label = "Required inputs"
    min_items = 1

    def with_input(self, input_name: str) -> "RequiredInputs":
        """A new list with one more input. A blank name is refused; a repeated name is kept, as it always was."""
        return self.with_item(input_name)
