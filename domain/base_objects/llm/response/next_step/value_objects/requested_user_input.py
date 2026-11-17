from domain.base_objects._shared.value_objects.text_list import TextList


class RequestedUserInput(TextList):
    """schema: next_step.requested_user_input. What to ask the user when the status is `awaiting_user_input`: at least one item."""
    label = "Requested user input"
    min_items = 1

    def with_input(self, input_value: str) -> "RequestedUserInput":
        """A new list with one more thing to ask. A blank text, or one already in the list, is refused."""
        return self.with_item(input_value, unique=True)
