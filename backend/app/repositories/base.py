"""Repository interface for facility data access."""

from __future__ import annotations

from typing import Optional, Protocol

from app.schemas.facility import (
    FacilityDetail,
    FacilityFilterQuery,
    FacilityMapPin,
    FilterOptionsResponse,
)


class FacilityRepository(Protocol):
    """Contract implemented by both CSV (local) and Impala (Kerberos) repositories."""

    def list_facilities(self, query: FacilityFilterQuery) -> tuple[list[FacilityMapPin], int]:
        """Return filtered facilities and total matching count."""
        ...

    def get_facility(self, canonical_facility_id: str) -> Optional[FacilityDetail]:
        """Return a single facility's minimized detail by canonical ID."""
        ...

    def get_filter_options(
        self,
        district: Optional[str] = None,
        mandal: Optional[str] = None,
        city: Optional[str] = None,
        category: Optional[str] = None,
    ) -> FilterOptionsResponse:
        """Return cascading filter options, nested hierarchy, and town centroids."""
        ...
