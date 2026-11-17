from typing import Dict, List

from domain.base_objects.flow.entities.flow_state import FlowState


def history_as_dicts(state: FlowState) -> List[Dict[str, str]]:
    """The earlier turns as the steps are told them: `{"role", "content"}`, oldest first."""
    return [message.to_dict() for message in state.history]


def answers_as_dicts(state: FlowState) -> List[Dict[str, str]]:
    """What the user said when the flow stopped to ask: `{"question", "answer"}`, oldest first."""
    return [{"question": question, "answer": answer} for question, answer in state.answers]


def add_answer(state: FlowState, question: str, answer: str) -> None:
    state.answers.append((question, answer))


def message_with_history(state: FlowState) -> str:
    """The user message with the earlier turns before it and the answers the user gave after it, as one text for the model."""
    text = state.message

    if state.history:
        turns = "\n".join(f"{message.role.value}: {message.content.value}" for message in state.history)
        text = f"Conversation so far:\n{turns}\n\nCurrent user message:\n{state.message}"

    if state.answers:
        given = "\n".join(f"- Asked: {question} Answer: {answer}" for question, answer in state.answers)
        text = f"{text}\n\nInformation the user gave when asked:\n{given}"

    return text
