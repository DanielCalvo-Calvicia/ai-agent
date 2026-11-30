from engine.domain.base_objects._shared.value_objects.text_list import TextList


# Used by: `Action`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py
# Used for: the field `action.dependencies` of the answer schema the models write.
class Dependencies(TextList):
    """schema: action.dependencies. The ids of the actions this one waits for; may be empty. A text is never blank."""
    label = "Action dependencies"

    def with_dependency(self, dependency_id: str) -> "Dependencies":
        """A new list that also waits for `dependency_id`. A blank id, or one already in the list, is refused."""
        return self.with_item(dependency_id, unique=True)
