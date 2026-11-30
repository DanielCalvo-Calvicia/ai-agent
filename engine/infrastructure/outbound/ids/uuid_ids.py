import uuid

from engine.application.ports.outbound.ids_port import IdsPort


# Used by: `new_ids()`; the tests also use it.
# Path: composition_root/dependencies/engine/ids_dependencies.py
# Used for: Random ids: the session id as a UUID text (as before), the others as 32 hex characters, and the 12-character id of an LLM call.
class UuidIds(IdsPort):
    """Random ids: the session id as a UUID text (as before), the others as 32 hex characters, and the 12-character id of an LLM call."""

    def new_session_id(self) -> str:
        return str(uuid.uuid4())

    def new_pause_id(self) -> str:
        return uuid.uuid4().hex

    def new_trace_id(self) -> str:
        return uuid.uuid4().hex

    def new_request_id(self) -> str:
        return uuid.uuid4().hex[:12]
