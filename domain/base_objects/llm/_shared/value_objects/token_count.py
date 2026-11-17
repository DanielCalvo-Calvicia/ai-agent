from dataclasses import dataclass
from typing import Dict


@dataclass
class TokenCount:
    """Accumulated token counts plus a request counter."""
    prompt: int = 0
    completion: int = 0
    total: int = 0
    requests: int = 0

    def add(self, prompt: int, completion: int, total: int) -> None:
        self.prompt += prompt
        self.completion += completion
        self.total += total
        self.requests += 1

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt": self.prompt,
            "completion": self.completion,
            "total": self.total,
            "requests": self.requests,
        }
