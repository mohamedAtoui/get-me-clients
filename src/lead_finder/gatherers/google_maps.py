"""Google Maps Places API integration."""

from typing import Any, Optional

import httpx

from ..core.rate_limiter import RateLimiter
from ..models import Lead
from .base import BaseGatherer


class GoogleMapsGatherer(BaseGatherer):
    """Gather leads from Google Maps Places API."""

    BASE_URL = "https://maps.googleapis.com/maps/api/place"

    def __init__(self, api_key: str, rate_limiter: Optional[RateLimiter] = None):
        self.api_key = api_key
        self.rate_limiter = rate_limiter or RateLimiter()
        self._client: Optional[httpx.AsyncClient] = None
        self.max_pages = 3
        self.max_results = 60

    @property
    def name(self) -> str:
        return "google_maps"

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client

    async def gather(
        self,
        specialty: str,
        city: str,
        country: str,
    ) -> list[Lead]:
        """Search Google Maps for leads."""
        query = f"{specialty} doctor in {city}, {country}"
        leads: list[Lead] = []

        places = await self._text_search(query)
        for place in places[: self.max_results]:
            details = await self._get_place_details(place.get("place_id", ""))
            lead = self._parse_place_to_lead(place, details)
            if lead:
                leads.append(lead)

        return leads

    async def _text_search(self, query: str) -> list[dict[str, Any]]:
        """Perform text search."""
        await self.rate_limiter.acquire()

        client = await self._get_client()
        url = f"{self.BASE_URL}/textsearch/json"

        all_places: list[dict[str, Any]] = []
        next_page_token: Optional[str] = None

        for _ in range(self.max_pages):
            params = {
                "query": query,
                "key": self.api_key,
            }
            if next_page_token:
                params["pagetoken"] = next_page_token

            data = await self._request(client, url, params)

            if data.get("status") not in ("OK", "ZERO_RESULTS"):
                raise RuntimeError(
                    "Google Maps rejected text search; check API configuration/quota"
                )

            places = data.get("results", [])
            all_places.extend(places[: max(0, self.max_results - len(all_places))])

            # Check for more pages
            next_page_token = data.get("next_page_token")
            if not next_page_token or len(all_places) >= self.max_results:
                break

            # Google requires a delay before using next_page_token
            import asyncio

            await asyncio.sleep(2)
            await self.rate_limiter.acquire()

        return all_places

    async def _get_place_details(self, place_id: str) -> dict[str, Any]:
        """Get detailed information for a place."""
        if not place_id:
            raise RuntimeError("Google Maps result is missing a place identifier")

        await self.rate_limiter.acquire()

        client = await self._get_client()
        url = f"{self.BASE_URL}/details/json"

        fields = (
            "name,formatted_address,formatted_phone_number,"
            "international_phone_number,website,rating,user_ratings_total,types"
        )
        params = {
            "place_id": place_id,
            "fields": fields,
            "key": self.api_key,
        }

        data = await self._request(client, url, params)

        if data.get("status") == "OK":
            return data.get("result", {})

        raise RuntimeError("Google Maps rejected place details; query remains incomplete")

    async def _request(self, client, url, params):
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            # Provider URLs include the API key; never persist exception URLs.
            raise RuntimeError("Google Maps request failed; query remains incomplete") from None

    def _parse_place_to_lead(
        self, place: dict[str, Any], details: dict[str, Any]
    ) -> Optional[Lead]:
        """Parse Google Maps place to Lead model."""
        name = details.get("name") or place.get("name")
        if not name:
            return None

        # Extract city from address
        address = details.get("formatted_address") or place.get("formatted_address", "")
        city = self._extract_city(address)

        return Lead(
            name=name,
            address=address,
            city=city,
            phone=details.get("international_phone_number")
            or details.get("formatted_phone_number"),
            website=details.get("website"),
            rating=details.get("rating") or place.get("rating"),
            reviews_count=details.get("user_ratings_total") or place.get("user_ratings_total"),
            place_id=place.get("place_id"),
            source="google_maps",
        )

    def _extract_city(self, address: str) -> Optional[str]:
        """Extract city from address string."""
        if not address:
            return None

        # Simple extraction - city is usually before country
        parts = [p.strip() for p in address.split(",")]
        if len(parts) >= 2:
            # Return second to last part (before country)
            return parts[-2] if parts[-1].lower().strip() in ("algeria", "algérie") else parts[-1]

        return None

    async def health_check(self) -> bool:
        """Check if Google Maps API is accessible."""
        try:
            client = await self._get_client()
            url = f"{self.BASE_URL}/textsearch/json"
            params = {"query": "test", "key": self.api_key}
            response = await client.get(url, params=params)
            data = response.json()
            return data.get("status") in ("OK", "ZERO_RESULTS")
        except Exception:
            return False

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
