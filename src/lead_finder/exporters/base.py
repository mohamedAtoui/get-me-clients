"""Abstract base class for exporters."""

from abc import ABC, abstractmethod

from ..models import Lead


class BaseExporter(ABC):
    """Abstract base for data exporters."""

    @property
    @abstractmethod
    def file_extension(self) -> str:
        """File extension for this exporter."""
        pass

    @property
    @abstractmethod
    def content_type(self) -> str:
        """MIME content type for this exporter."""
        pass

    @abstractmethod
    def export(self, leads: list[Lead]) -> bytes:
        """Export leads to bytes.

        Args:
            leads: List of leads to export

        Returns:
            Exported data as bytes
        """
        pass
