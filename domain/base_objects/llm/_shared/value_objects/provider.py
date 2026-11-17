from enum import Enum


class Provider(str, Enum):
    """The providers whose models the code knows. The value is the name `SelectedModel.provider` has always given (upper case)."""
    OPENAI = "OPENAI"
    GOOGLE = "GOOGLE"
    ANTHROPIC = "ANTHROPIC"
    MISTRAL = "MISTRAL"
    GROQ = "GROQ"
    COHERE = "COHERE"
    OLLAMA = "OLLAMA"
