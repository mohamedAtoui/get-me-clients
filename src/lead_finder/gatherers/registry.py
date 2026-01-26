"""Plugin registry for gatherers."""

from typing import Optional

from .base import BaseGatherer


class GathererRegistry:
    """Registry for data gatherer plugins."""

    def __init__(self):
        self._gatherers: dict[str, BaseGatherer] = {}

    def register(self, name: str, gatherer: BaseGatherer) -> None:
        """Register a gatherer."""
        self._gatherers[name] = gatherer

    def get(self, name: str) -> Optional[BaseGatherer]:
        """Get a gatherer by name."""
        return self._gatherers.get(name)

    def list_all(self) -> list[str]:
        """List all registered gatherer names."""
        return list(self._gatherers.keys())

    def unregister(self, name: str) -> None:
        """Unregister a gatherer."""
        self._gatherers.pop(name, None)


# Global registry instance
gatherer_registry = GathererRegistry()
