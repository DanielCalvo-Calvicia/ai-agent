from typing import Any

from pydantic import BaseModel


# Used by: `AdminRoutes`.
# Path: client_connection/infrastructure/inbound/rest/routes/admin_routes.py
# Used for: The body of a request to add or replace a definition: its content, a JSON object (or, for a prompt, the text).
class DefinitionContentDTO(BaseModel):
    """The body of a request to add or replace a definition: its content, a JSON object (or, for a prompt, the text)."""
    content: Any
