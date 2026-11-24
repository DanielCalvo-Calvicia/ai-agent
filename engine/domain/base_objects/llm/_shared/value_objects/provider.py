from enum import Enum


# Used by: `SelectedModel`; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/value_objects/selected_model.py
# Used for: The providers whose models the code knows.
class Provider(str, Enum):
    """The providers whose models the code knows. The value is the name `SelectedModel.provider` has always given (upper case)."""
    OPENAI = "OPENAI"
    GOOGLE = "GOOGLE"
    ANTHROPIC = "ANTHROPIC"
    MISTRAL = "MISTRAL"
    GROQ = "GROQ"
    COHERE = "COHERE"
    OLLAMA = "OLLAMA"
