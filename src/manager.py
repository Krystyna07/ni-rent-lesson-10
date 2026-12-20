"""Manager class for handling apartment management operations."""

from typing import List
from datetime import datetime

from src.models import (
    Apartment,
    Bill,
    Parameters,
    Tenant,
    ApartmentEvent,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
    ApartmentSettlement,
)


class Manager:
    """Manage apartments, tenants, transfers, bills, and apartment events.

    Loads domain data from JSON files specified in ``Parameters`` and provides
    methods for settlements, validation, tax calculation, and reporting.
    """

    def __init__(self, parameters: Parameters):
        """Initialize the manager and load primary domain data.

        Args:
        ----
            parameters (Parameters): Configuration object containing paths to
                JSON data files and financial limits.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> "apart-polanka" in manager.apartments
            True

        """
        self.parameters: Parameters = parameters
        """Configuration parameters defining JSON file paths and transfer limits."""

        self.apartments: dict[str, Apartment] = {}
        """Dictionary mapping apartment keys to ``Apartment`` instances."""

        self.tenants: dict[str, Tenant] = {}
        """Dictionary mapping tenant keys to ``Tenant`` instances."""

        self.transfers: list[Transfer] = []
        """List of all loaded ``Transfer`` records."""

        self.bills: list[Bill] = []
        """List of all loaded ``Bill`` records."""

        self.tenants_blacklist: list[TenantBlacklistEntry] = []
        """List of ``TenantBlacklistEntry`` records for blacklisted tenants."""

        self.apartment_events: list[ApartmentEvent] = []
        """List of ``ApartmentEvent`` records loaded via ``load_additional_data``."""

        self.load_data()

    def load_data(self):
        """Load primary data from JSON files configured in ``self.parameters``.

        Populates ``apartments``, ``tenants``, ``transfers``, ``bills``,
        and ``tenants_blacklist``.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.load_data()
            >>> len(manager.tenants)
            3

        """
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load additional data such as apartment events from JSON files.

        Populates ``apartment_events`` using
        ``self.parameters.apartment_events_json_path``.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.load_additional_data()
            >>> len(manager.apartment_events)
            3

        """
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """Generate a report of apartment events for a given apartment.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            only_unsolved (bool): If True, include only unresolved events.
                Defaults to True.

        Returns:
        -------
            List[ApartmentEvent]: Matching ApartmentEvent records.

        Raises:
        ------
            ValueError: If apartment_key does not exist in self.apartments.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.load_additional_data()
            >>> events = manager.generate_apartment_events_report("apart-polanka")
            >>> len(events)
            3

        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """Check whether every tenant references an existing apartment key.

        Returns:
        -------
            bool: True if all tenant apartment keys exist in self.apartments,
                False otherwise.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenants_apartment_keys()
            True

        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Retrieve an apartment by its key.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.

        Returns:
        -------
            Apartment | None: Matching Apartment instance, or None if not found.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> apartment = manager.get_apartment("apart-polanka")
            >>> apartment.name
            'Polanka'

        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """Calculate total bill costs for an apartment, optionally filtered by period.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int | None): Optional settlement year filter. Defaults to None.
            month (int | None): Optional settlement month filter (1-12).
                Defaults to None.

        Returns:
        -------
            float | None: Total cost in PLN for matching bills, or None if
                apartment_key does not exist.

        Raises:
        ------
            ValueError: If month is provided and not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_apartment_costs("apart-polanka", year=2025, month=1)
            910.0

        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """Build an apartment settlement summary for a given month and year.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            ApartmentSettlement | None: Settlement object containing total due
                bill costs, or None if the apartment does not exist.

        Raises:
        ------
            ValueError: If month is not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> settlement = manager.get_settlement("apart-polanka", year=2025, month=1)
            >>> settlement.total_due_pln
            910.0

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """Split an apartment settlement equally among its tenants.

        Args:
        ----
            apartment_settlement (ApartmentSettlement): Apartment settlement to
                distribute across tenants.

        Returns:
        -------
            List[TenantSettlement] | None: List of TenantSettlement objects
                for tenants in the apartment (empty list if none), or None
                if the apartment does not exist.

        Raises:
        ------
            ValueError: If apartment_settlement.month is not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> settlement = manager.get_settlement("apart-polanka", year=2025, month=1)
            >>> tenant_settlements = manager.create_tenants_settlements(settlement)
            >>> len(tenant_settlements)
            3

        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """Return names of tenants who underpaid their share for a given period.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            List[str]: Full names of tenants whose transfers for the period are
                lower than their due share.

        Raises:
        ------
            ValueError: If month is not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_debtors("apart-polanka", year=2025, month=1)
            []

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """Calculate monthly tax based on total transfer income.

        Args:
        ----
            year (int): Settlement year.
            month (int): Settlement month (1-12).
            tax_rate (float): Tax rate as a decimal fraction (e.g., 0.085
                for 8.5%).

        Returns:
        -------
            float: Tax amount in PLN rounded to the nearest whole unit.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.calculate_tax(year=2025, month=1, tax_rate=0.085)
            638.0

        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """Compare total paid deposit transfers against required tenant deposits.

        Returns:
        -------
            float: Difference between received deposit transfers and total
                required deposits in PLN (negative values indicate a shortfall).

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_deposits()
            -8700.0

        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """Calculate the annual balance for a given year based on transfers and bills.

        Args:
        ----
            year (int): The year for which to calculate the balance.

        Returns:
        -------
            float: The annual balance (total transfer income minus total bills)
                in PLN.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_annual_balance(year=2025)
            6490.0

        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """Check whether an apartment has any bills for a given period.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            bool: True if at least one matching bill exists, False otherwise.

        Raises:
        ------
            ValueError: If month is not between 1 and 12 or apartment_key does
                not exist in self.apartments.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.has_any_bills("apart-polanka", year=2025, month=1)
            True

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """Check whether all transfer amounts fall within configured limits.

        Validates that each transfer amount is between
        ``-self.parameters.max_refund_pln`` and
        ``self.parameters.max_transfer_pln`` inclusive.

        Returns:
        -------
            bool: True if all transfers are within range, False otherwise.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_amount_range()
            True

        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """Check whether a tenant appears on the blacklist.

        Args:
        ----
            tenant_name (str): Full name of the tenant to check.

        Returns:
        -------
            bool: True if the tenant is blacklisted, False otherwise.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenant_blacklist("Jan Nowak")
            True

        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """Verify that every transfer references a valid tenant and agreement period.

        Checks that each transfer's tenant key exists in ``self.tenants`` and
        that any specified ``settlement_year`` falls within the tenant's
        agreement years.

        Returns:
        -------
            bool: True if all transfers pass validation, False otherwise.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_tenant()
            True

        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True
