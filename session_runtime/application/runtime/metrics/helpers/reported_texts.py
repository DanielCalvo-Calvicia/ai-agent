import json
from typing import Optional

from engine.domain.base_objects.llm.request.request import Request
from session_runtime.domain.base_objects.default_response.response import Response

MAX_REPORTED_CHARS = 100_000


# Used by: `CallRecorder`, `RecordingModelCaller`; the tests also use it.
# Path: session_runtime/application/runtime/llm/call_recorder.py, session_runtime/application/runtime/llm/recording_model_caller.py
# Used for: What was sent to the model, as the usage report shows it: the system prompt and the message, as chat messages, cut at 100,000 characters.
def reported_input_text(request: Optional[Request]) -> Optional[str]:
    """What was sent to the model, as the usage report shows it: the system prompt and the message, as chat messages, cut at 100,000 characters. They hold the user's words
    and what a tool returned: they go to the trace (Langfuse, security.md) and nowhere else, never to a log line. It was `ReportedTexts.input_of`."""
    if request is None:
        return None
    messages = []
    for message in (request.system_prompt, request.message):
        if message is not None:
            messages.append(message.to_dict())
    return json.dumps(messages, ensure_ascii=False)[:MAX_REPORTED_CHARS]


# Used by: `CallRecorder`, `RecordingModelCaller`; the tests also use it.
# Path: session_runtime/application/runtime/llm/call_recorder.py, session_runtime/application/runtime/llm/recording_model_caller.py
# Used for: What the model answered, as the usage report shows it: its JSON object, or its text, cut at 100,000 characters.
def reported_output_text(response: Response) -> Optional[str]:
    """What the model answered, as the usage report shows it: its JSON object, or its text, cut at 100,000 characters. It was `ReportedTexts.output_of`."""
    if response.raw is not None:
        return json.dumps(response.raw, ensure_ascii=False, default=str)[:MAX_REPORTED_CHARS]
    if response.text:
        return response.text[:MAX_REPORTED_CHARS]
    return None
