"""Source adapter base class."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any


class SourceAdapter(ABC):
    name: str = "base"
    requires_env: list[str] = []

    def is_available(self) -> bool:
        return all(os.environ.get(key) for key in self.requires_env)

    @abstractmethod
    def search(self, query: str, **kwargs: Any) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def fetch(self, url: str, **kwargs: Any) -> dict[str, Any]:
        raise NotImplementedError

    def unavailable_message(self) -> str:
        missing = [k for k in self.requires_env if not os.environ.get(k)]
        if missing:
            return f"Adapter {self.name} unavailable; missing env: {', '.join(missing)}"
        return f"Adapter {self.name} unavailable."
