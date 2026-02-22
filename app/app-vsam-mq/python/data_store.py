"""
Account data store replacing VSAM file access.

The original COBOL programs (COACCT01.cbl) accessed account records from a
VSAM KSDS file named ``ACCTDAT`` using ``EXEC CICS READ``.  This module
replaces that with a SQLite database, preserving the same record layout
defined in the ``CVACT01Y.cpy`` copybook.

Original COBOL record layout (CVACT01Y.cpy, RECLN 300):
    01  ACCOUNT-RECORD.
        05  ACCT-ID                     PIC 9(11).
        05  ACCT-ACTIVE-STATUS          PIC X(01).
        05  ACCT-CURR-BAL               PIC S9(10)V99.
        05  ACCT-CREDIT-LIMIT           PIC S9(10)V99.
        05  ACCT-CASH-CREDIT-LIMIT      PIC S9(10)V99.
        05  ACCT-OPEN-DATE              PIC X(10).
        05  ACCT-EXPIRAION-DATE         PIC X(10).
        05  ACCT-REISSUE-DATE           PIC X(10).
        05  ACCT-CURR-CYC-CREDIT        PIC S9(10)V99.
        05  ACCT-CURR-CYC-DEBIT         PIC S9(10)V99.
        05  ACCT-ADDR-ZIP               PIC X(10).
        05  ACCT-GROUP-ID               PIC X(10).
        05  FILLER                       PIC X(178).
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from decimal import Decimal

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Account record dataclass  (mirrors CVACT01Y.cpy)
# ---------------------------------------------------------------------------


@dataclass
class AccountRecord:
    """Python representation of the COBOL ACCOUNT-RECORD.

    All monetary fields use :class:`~decimal.Decimal` to preserve precision,
    matching the COBOL ``PIC S9(10)V99`` (12-digit packed decimal with 2
    implied decimal places).
    """

    acct_id: str  # PIC 9(11)
    active_status: str  # PIC X(01)  ('Y' or 'N')
    curr_bal: Decimal  # PIC S9(10)V99
    credit_limit: Decimal  # PIC S9(10)V99
    cash_credit_limit: Decimal  # PIC S9(10)V99
    open_date: str  # PIC X(10)  e.g. "2023-01-15"
    expiration_date: str  # PIC X(10)
    reissue_date: str  # PIC X(10)
    curr_cyc_credit: Decimal  # PIC S9(10)V99
    curr_cyc_debit: Decimal  # PIC S9(10)V99
    addr_zip: str = ""  # PIC X(10)
    group_id: str = ""  # PIC X(10)

    def format_response(self) -> str:
        """Format account data for the MQ response message.

        Reproduces the layout built in COBOL ``WS-ACCT-RESPONSE``
        (COACCT01.cbl lines 130-169), assembling labelled fields into
        a single string.
        """
        parts = [
            f"ACCOUNT ID : {self.acct_id}",
            f"ACCOUNT STATUS : {self.active_status}",
            f"BALANCE : {self.curr_bal}",
            f"CREDIT LIMIT : {self.credit_limit}",
            f"CASH LIMIT : {self.cash_credit_limit}",
            f"OPEN DATE : {self.open_date}",
            f"EXPR DATE : {self.expiration_date}",
            f"REIS DATE : {self.reissue_date}",
            f"CREDIT BAL : {self.curr_cyc_credit}",
            f"DEBIT BAL : {self.curr_cyc_debit}",
            f"GROUP ID : {self.group_id}",
        ]
        return "".join(parts)


# ---------------------------------------------------------------------------
# Data store (SQLite replacement for VSAM)
# ---------------------------------------------------------------------------


class AccountDataStore:
    """SQLite-backed account data store replacing VSAM ``ACCTDAT``.

    The constructor creates the schema if the database file does not
    already contain the ``accounts`` table.
    """

    DDL = """
    CREATE TABLE IF NOT EXISTS accounts (
        acct_id             TEXT PRIMARY KEY,
        active_status       TEXT NOT NULL DEFAULT 'Y',
        curr_bal            TEXT NOT NULL DEFAULT '0.00',
        credit_limit        TEXT NOT NULL DEFAULT '0.00',
        cash_credit_limit   TEXT NOT NULL DEFAULT '0.00',
        open_date           TEXT NOT NULL DEFAULT '',
        expiration_date     TEXT NOT NULL DEFAULT '',
        reissue_date        TEXT NOT NULL DEFAULT '',
        curr_cyc_credit     TEXT NOT NULL DEFAULT '0.00',
        curr_cyc_debit      TEXT NOT NULL DEFAULT '0.00',
        addr_zip            TEXT NOT NULL DEFAULT '',
        group_id            TEXT NOT NULL DEFAULT ''
    )
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        """Create tables if they don't exist."""
        conn = self._get_connection()
        conn.execute(self.DDL)
        conn.commit()
        logger.info("Account data store initialised at %s", self._db_path)

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self._db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def get_account(self, acct_id: str) -> AccountRecord | None:
        """Look up an account by its 11-digit ID.

        Maps to the COBOL ``EXEC CICS READ DATASET(ACCTDAT) ...`` in
        paragraph ``4000-PROCESS-REQUEST-REPLY`` of COACCT01.cbl.

        Args:
            acct_id: The account identifier (up to 11 characters, zero-padded
                     on the left in the original COBOL).

        Returns:
            An :class:`AccountRecord` if found, otherwise ``None``
            (equivalent to COBOL ``DFHRESP(NOTFND)``).
        """
        conn = self._get_connection()
        # Pad to 11 digits to match COBOL PIC 9(11) behaviour
        padded_id = acct_id.strip().zfill(11)
        cursor = conn.execute(
            "SELECT * FROM accounts WHERE acct_id = ?", (padded_id,)
        )
        row = cursor.fetchone()
        if row is None:
            logger.debug("Account %s not found", padded_id)
            return None

        return AccountRecord(
            acct_id=row["acct_id"],
            active_status=row["active_status"],
            curr_bal=Decimal(row["curr_bal"]),
            credit_limit=Decimal(row["credit_limit"]),
            cash_credit_limit=Decimal(row["cash_credit_limit"]),
            open_date=row["open_date"],
            expiration_date=row["expiration_date"],
            reissue_date=row["reissue_date"],
            curr_cyc_credit=Decimal(row["curr_cyc_credit"]),
            curr_cyc_debit=Decimal(row["curr_cyc_debit"]),
            addr_zip=row["addr_zip"],
            group_id=row["group_id"],
        )

    def upsert_account(self, record: AccountRecord) -> None:
        """Insert or update an account record.

        This has no direct COBOL equivalent; it exists to populate the
        SQLite database with test data that would normally reside in the
        VSAM file.
        """
        conn = self._get_connection()
        conn.execute(
            """
            INSERT INTO accounts (
                acct_id, active_status, curr_bal, credit_limit,
                cash_credit_limit, open_date, expiration_date, reissue_date,
                curr_cyc_credit, curr_cyc_debit, addr_zip, group_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(acct_id) DO UPDATE SET
                active_status     = excluded.active_status,
                curr_bal          = excluded.curr_bal,
                credit_limit      = excluded.credit_limit,
                cash_credit_limit = excluded.cash_credit_limit,
                open_date         = excluded.open_date,
                expiration_date   = excluded.expiration_date,
                reissue_date      = excluded.reissue_date,
                curr_cyc_credit   = excluded.curr_cyc_credit,
                curr_cyc_debit    = excluded.curr_cyc_debit,
                addr_zip          = excluded.addr_zip,
                group_id          = excluded.group_id
            """,
            (
                record.acct_id.zfill(11),
                record.active_status,
                str(record.curr_bal),
                str(record.credit_limit),
                str(record.cash_credit_limit),
                record.open_date,
                record.expiration_date,
                record.reissue_date,
                str(record.curr_cyc_credit),
                str(record.curr_cyc_debit),
                record.addr_zip,
                record.group_id,
            ),
        )
        conn.commit()
        logger.debug("Upserted account %s", record.acct_id)

    def close(self) -> None:
        """Close the database connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None
