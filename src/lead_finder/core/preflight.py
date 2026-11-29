"""Bounded request estimates using application limits and optional user-set rates."""

from decimal import Decimal

from ..models.search_criteria import SearchCriteria


def estimate_requests(
    criteria: SearchCriteria, *, completed=(), search_price=None, details_price=None
):
    queries = {
        (wilaya, specialty) for wilaya in criteria.wilayas for specialty in criteria.specialties
    }
    remaining = len(queries - set(completed))
    searches = remaining * criteria.max_pages_per_query
    details = remaining * criteria.max_results_per_query
    known = search_price is not None and details_price is not None
    cost = (
        (Decimal(str(search_price)) * searches + Decimal(str(details_price)) * details) / 1000
        if known
        else None
    )
    return {
        "total_queries": len(queries),
        "remaining_queries": remaining,
        "minimum_requests": remaining,
        "maximum_search_requests": searches,
        "maximum_details_requests": details,
        "maximum_requests": searches + details,
        "estimated_cost_upper_usd": str(cost) if known else None,
        "pricing": "user_configured_rates" if known else "unknown; no live pricing assumed",
        "limits": {
            "pages_per_query": criteria.max_pages_per_query,
            "results_per_query": criteria.max_results_per_query,
        },
        "excludes": (
            "Earlier attempts, repeated in-flight queries, provider taxes/credits, "
            "optional question generation."
        ),
    }
