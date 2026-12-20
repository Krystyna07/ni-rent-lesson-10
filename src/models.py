"""Data models for the apartment management system."""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """Configuration parameters for the apartment management system.

    Example:
    -------
        >>> params = Parameters(max_transfer_pln=5000.0)
        >>> params.apartments_json_path
        'data/apartments.json'

    """

    apartments_json_path: str = "data/apartments.json"
    """Path to the JSON file containing apartment definitions."""

    tenants_json_path: str = "data/tenants.json"
    """Path to the JSON file containing tenant records."""

    transfers_json_path: str = "data/transfers.json"
    """Path to the JSON file containing financial transfers."""

    bills_json_path: str = "data/bills.json"
    """Path to the JSON file containing apartment bills."""

    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    """Path to the JSON file containing blacklisted tenants."""

    apartment_events_json_path: str = "data/apartment_events.json"
    """Path to the JSON file containing apartment events and issues."""

    max_transfer_pln: float = 4500.0
    """Maximum allowed incoming transfer amount in PLN."""

    max_refund_pln: float = 2500.0
    """Maximum allowed outgoing refund amount in PLN (used as ``-max_refund_pln``)."""


class Room(BaseModel):
    """A room model within an apartment."""

    name: str
    """Human-readable name of the room."""

    area_m2: float
    """Floor area of the room in square meters."""


class Apartment(BaseModel):
    """An apartment model containing details about the apartment and its rooms."""

    key: str
    """Unique identifier of the apartment (e.g., ``"apart-polanka"``)."""

    name: str
    """Display name of the apartment."""

    location: str
    """Street address or location of the apartment."""

    area_m2: float
    """Total floor area of the apartment in square meters."""

    rooms: Dict[str, Room]
    """Mapping of room keys to ``Room`` instances belonging to the apartment."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """Load apartments from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with apartment data.

        Returns:
        -------
            Dict[str, Apartment]: Mapping of apartment keys to Apartment instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a dictionary.

        Example:
        -------
            >>> apartments = Apartment.from_json_file("data/apartments.json")
            >>> "apart-polanka" in apartments
            True

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """A tenant model in the apartment management system."""

    name: str
    """Full name of the tenant."""

    apartment: str
    """Key of the apartment rented by the tenant."""

    room: str
    """Key of the room assigned to the tenant."""

    rent_pln: float
    """Monthly rent amount in PLN."""

    deposit_pln: float
    """Required security deposit amount in PLN."""

    date_agreement_from: str
    """Lease start date in ``YYYY-MM-DD`` format."""

    date_agreement_to: str
    """Lease end date in ``YYYY-MM-DD`` format."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """Load tenants from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with tenant data.

        Returns:
        -------
            Dict[str, Tenant]: Mapping of tenant keys to Tenant instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a dictionary.

        Example:
        -------
            >>> tenants = Tenant.from_json_file("data/tenants.json")
            >>> tenants["tenant-1"].name
            'Jan Nowak'

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """A blacklist entry for a tenant in the apartment management system."""

    tenant: str
    """Full name of the blacklisted tenant."""

    reason: str
    """Reason why the tenant was added to the blacklist."""

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """Load tenant blacklist entries from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with blacklist entries.

        Returns:
        -------
            List[TenantBlacklistEntry]: List of TenantBlacklistEntry instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a list.

        Example:
        -------
            >>> entries = TenantBlacklistEntry.from_json_file("data/tenants_blacklist.json")
            >>> entries[0].tenant
            'Jan Nowak'

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """A transfer model representing a financial transaction."""

    amount_pln: float
    """Transfer amount in PLN (positive for payments, negative for refunds)."""

    date: str
    """Booking date of the transfer in ``YYYY-MM-DD`` format."""

    settlement_year: int | None
    """Settlement year the transfer applies to, or ``None`` if unassigned."""

    settlement_month: int | None
    """Settlement month (1-12) the transfer applies to, or ``None`` if unassigned."""

    tenant: str
    """Key identifying the tenant associated with the transfer."""

    type: str | None = None
    """Optional transfer category (e.g., ``"deposit"``)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """Load transfers from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with transfer data.

        Returns:
        -------
            List[Transfer]: List of Transfer instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a list.

        Example:
        -------
            >>> transfers = Transfer.from_json_file("data/transfers.json")
            >>> len(transfers) > 0
            True

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """A bill model representing a financial obligation for an apartment."""

    amount_pln: float
    """Bill amount in PLN."""

    date_due: str
    """Payment due date in ``YYYY-MM-DD`` format."""

    apartment: str
    """Key of the apartment to which the bill applies."""

    settlement_year: int
    """Settlement year the bill applies to."""

    settlement_month: int
    """Settlement month (1-12) the bill applies to."""

    type: str
    """Category of the bill (e.g., ``"rent"``, ``"electricity"``, ``"water"``)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """Load bills from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with bill data.

        Returns:
        -------
            List[Bill]: List of Bill instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a list.

        Example:
        -------
            >>> bills = Bill.from_json_file("data/bills.json")
            >>> bills[0].type
            'rent'

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """Financial summary for an apartment in a given month and year."""

    key: str
    """Unique settlement identifier formatted as ``"{apartment}-{year}-{month}"``."""

    apartment: str
    """Key of the settled apartment."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Total amount of apartment bills due in PLN."""

    total_transfers_pln: float = 0.0
    """Total transfers received for the apartment in PLN."""

    balance_pln: float = 0.0
    """Resulting financial balance for the apartment in PLN."""


class TenantSettlement(BaseModel):
    """Financial summary for a tenant in a given month and year."""

    tenant: str
    """Full name of the tenant."""

    apartment_settlement: str
    """Key of the parent ``ApartmentSettlement``."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Tenant's share of apartment costs due in PLN."""

    total_transfers_pln: float = 0.0
    """Total transfers paid by the tenant in PLN."""

    balance_pln: float = 0.0
    """Resulting financial balance for the tenant in PLN."""


class ApartmentEvent(BaseModel):
    """An event or maintenance issue related to an apartment."""

    date: str
    """Date when the event occurred or was reported in ``YYYY-MM-DD`` format."""

    apartment: str
    """Key of the apartment associated with the event."""

    amount_pln: float | None = None
    """Optional cost associated with the event in PLN."""

    tenant: str | None = None
    """Optional key of the tenant related to the event."""

    description: str
    """Human-readable description of the event or issue."""

    solved: bool = False
    """Flag indicating whether the event has been resolved."""

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """Load apartment events from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file with apartment event data.

        Returns:
        -------
            List[ApartmentEvent]: List of ApartmentEvent instances.

        Raises:
        ------
            AssertionError: If the loaded JSON root object is not a list.

        Example:
        -------
            >>> events = ApartmentEvent.from_json_file("data/apartment_events.json")
            >>> len(events) > 0
            True

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
