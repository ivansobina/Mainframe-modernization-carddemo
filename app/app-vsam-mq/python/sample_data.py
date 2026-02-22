"""
Sample account data for testing the CardDemo MQ Integration Service.

This module populates the SQLite database with representative account records
that mirror the data typically found in the VSAM ``ACCTDAT`` file on the
mainframe.
"""

from __future__ import annotations

from decimal import Decimal

from data_store import AccountDataStore, AccountRecord

# ---------------------------------------------------------------------------
# Sample accounts (representative of mainframe VSAM data)
# ---------------------------------------------------------------------------
SAMPLE_ACCOUNTS: list[AccountRecord] = [
    AccountRecord(
        acct_id="00000000001",
        active_status="Y",
        curr_bal=Decimal("1500.00"),
        credit_limit=Decimal("5000.00"),
        cash_credit_limit=Decimal("1500.00"),
        open_date="2020-01-15",
        expiration_date="2025-01-15",
        reissue_date="2024-01-15",
        curr_cyc_credit=Decimal("200.00"),
        curr_cyc_debit=Decimal("350.00"),
        addr_zip="10001",
        group_id="GRP001",
    ),
    AccountRecord(
        acct_id="00000000002",
        active_status="Y",
        curr_bal=Decimal("3200.50"),
        credit_limit=Decimal("10000.00"),
        cash_credit_limit=Decimal("3000.00"),
        open_date="2019-06-20",
        expiration_date="2024-06-20",
        reissue_date="2023-06-20",
        curr_cyc_credit=Decimal("500.00"),
        curr_cyc_debit=Decimal("125.75"),
        addr_zip="90210",
        group_id="GRP002",
    ),
    AccountRecord(
        acct_id="00000000003",
        active_status="N",
        curr_bal=Decimal("0.00"),
        credit_limit=Decimal("2000.00"),
        cash_credit_limit=Decimal("500.00"),
        open_date="2018-03-10",
        expiration_date="2023-03-10",
        reissue_date="2022-03-10",
        curr_cyc_credit=Decimal("0.00"),
        curr_cyc_debit=Decimal("0.00"),
        addr_zip="60601",
        group_id="GRP001",
    ),
    AccountRecord(
        acct_id="00000000010",
        active_status="Y",
        curr_bal=Decimal("7890.25"),
        credit_limit=Decimal("15000.00"),
        cash_credit_limit=Decimal("5000.00"),
        open_date="2021-11-01",
        expiration_date="2026-11-01",
        reissue_date="2025-11-01",
        curr_cyc_credit=Decimal("1200.00"),
        curr_cyc_debit=Decimal("800.50"),
        addr_zip="30301",
        group_id="GRP003",
    ),
    AccountRecord(
        acct_id="00000000100",
        active_status="Y",
        curr_bal=Decimal("450.00"),
        credit_limit=Decimal("3000.00"),
        cash_credit_limit=Decimal("1000.00"),
        open_date="2022-07-22",
        expiration_date="2027-07-22",
        reissue_date="2026-07-22",
        curr_cyc_credit=Decimal("100.00"),
        curr_cyc_debit=Decimal("50.00"),
        addr_zip="75201",
        group_id="GRP002",
    ),
]


def seed_sample_accounts(store: AccountDataStore) -> int:
    """Insert all sample accounts into the data store.

    Args:
        store: An open :class:`AccountDataStore` instance.

    Returns:
        Number of accounts seeded.
    """
    for account in SAMPLE_ACCOUNTS:
        store.upsert_account(account)
    return len(SAMPLE_ACCOUNTS)
