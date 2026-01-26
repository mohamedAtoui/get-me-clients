"""Abstract base class for lead gatherers."""

from abc import ABC, abstractmethod

from ..models import Lead


class BaseGatherer(ABC):
    """Abstract base for data gatherers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique name for this gatherer."""
        pass

    @abstractmethod
    async def gather(
        self,
        specialty: str,
        city: str,
        country: str,
    ) -> list[Lead]:
        """Gather leads for the given criteria.

        Args:
            specialty: Medical specialty or profession to search
            city: City/wilaya to search in
            country: Country name

        Returns:
            List of Lead objects
        """
        pass

    async def health_check(self) -> bool:
        """Check if the gatherer is operational."""
        return True
