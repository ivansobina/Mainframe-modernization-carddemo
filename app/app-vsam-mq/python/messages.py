"""
Message format definitions for the CardDemo MQ Integration Service.

These dataclasses replicate the COBOL copybook message layouts used by
CODATE01.cbl and COACCT01.cbl, adapted to Python's type system.

Original COBOL message formats:
    01 DATE-REQUEST-MSG.
       05 REQUEST-TYPE        PIC X(4) VALUE 'DATE'.
       05 REQUEST-ID          PIC X(8).

    01 DATE-RESPONSE-MSG.
       05 RESPONSE-TYPE       PIC X(4) VALUE 'DATE'.
       05 RESPONSE-ID         PIC X(8).
       05 SYSTEM-DATE         PIC X(10).

    01 ACCT-REQUEST-MSG.
       05 REQUEST-TYPE        PIC X(4) VALUE 'ACCT'.
       05 REQUEST-ID          PIC X(8).
       05 ACCOUNT-NUMBER      PIC X(11).

    01 ACCT-RESPONSE-MSG.
       05 RESPONSE-TYPE       PIC X(4) VALUE 'ACCT'.
       05 RESPONSE-ID         PIC X(8).
       05 ACCOUNT-DATA        PIC X(300).
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Field width constants (matching COBOL PIC lengths)
# ---------------------------------------------------------------------------
REQUEST_TYPE_LEN = 4
REQUEST_ID_LEN = 8
ACCOUNT_NUMBER_LEN = 11
SYSTEM_DATE_LEN = 10
ACCOUNT_DATA_LEN = 300

# Request type constants
REQUEST_TYPE_DATE = "DATE"
REQUEST_TYPE_ACCT = "ACCT"

# Function codes used in the raw request message (from REQUEST-MSG-COPY)
FUNCTION_INQUIRE_ACCOUNT = "INQA"


# ---------------------------------------------------------------------------
# Date messages
# ---------------------------------------------------------------------------
@dataclass
class DateRequest:
    """Date inquiry request message.

    Maps to COBOL ``DATE-REQUEST-MSG``.
    """

    request_type: str = REQUEST_TYPE_DATE
    request_id: str = ""

    def to_bytes(self) -> bytes:
        """Serialize to fixed-width byte format matching COBOL layout."""
        return (
            self.request_type.ljust(REQUEST_TYPE_LEN)
            + self.request_id.ljust(REQUEST_ID_LEN)
        ).encode("utf-8")

    @classmethod
    def from_bytes(cls, data: bytes) -> DateRequest:
        """Deserialize from fixed-width byte format."""
        text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
        return cls(
            request_type=text[0:REQUEST_TYPE_LEN].strip(),
            request_id=text[REQUEST_TYPE_LEN : REQUEST_TYPE_LEN + REQUEST_ID_LEN].strip(),
        )


@dataclass
class DateResponse:
    """Date inquiry response message.

    Maps to COBOL ``DATE-RESPONSE-MSG``.
    """

    response_type: str = REQUEST_TYPE_DATE
    response_id: str = ""
    system_date: str = ""

    def to_bytes(self) -> bytes:
        """Serialize to fixed-width byte format matching COBOL layout."""
        return (
            self.response_type.ljust(REQUEST_TYPE_LEN)
            + self.response_id.ljust(REQUEST_ID_LEN)
            + self.system_date.ljust(SYSTEM_DATE_LEN)
        ).encode("utf-8")

    @classmethod
    def from_bytes(cls, data: bytes) -> DateResponse:
        """Deserialize from fixed-width byte format."""
        text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
        offset = 0
        response_type = text[offset : offset + REQUEST_TYPE_LEN].strip()
        offset += REQUEST_TYPE_LEN
        response_id = text[offset : offset + REQUEST_ID_LEN].strip()
        offset += REQUEST_ID_LEN
        system_date = text[offset : offset + SYSTEM_DATE_LEN].strip()
        return cls(
            response_type=response_type,
            response_id=response_id,
            system_date=system_date,
        )


# ---------------------------------------------------------------------------
# Account messages
# ---------------------------------------------------------------------------
@dataclass
class AccountRequest:
    """Account inquiry request message.

    Maps to COBOL ``ACCT-REQUEST-MSG``.
    """

    request_type: str = REQUEST_TYPE_ACCT
    request_id: str = ""
    account_number: str = ""

    def to_bytes(self) -> bytes:
        """Serialize to fixed-width byte format matching COBOL layout."""
        return (
            self.request_type.ljust(REQUEST_TYPE_LEN)
            + self.request_id.ljust(REQUEST_ID_LEN)
            + self.account_number.ljust(ACCOUNT_NUMBER_LEN)
        ).encode("utf-8")

    @classmethod
    def from_bytes(cls, data: bytes) -> AccountRequest:
        """Deserialize from fixed-width byte format."""
        text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
        offset = 0
        request_type = text[offset : offset + REQUEST_TYPE_LEN].strip()
        offset += REQUEST_TYPE_LEN
        request_id = text[offset : offset + REQUEST_ID_LEN].strip()
        offset += REQUEST_ID_LEN
        account_number = text[offset : offset + ACCOUNT_NUMBER_LEN].strip()
        return cls(
            request_type=request_type,
            request_id=request_id,
            account_number=account_number,
        )


@dataclass
class AccountResponse:
    """Account inquiry response message.

    Maps to COBOL ``ACCT-RESPONSE-MSG``.
    """

    response_type: str = REQUEST_TYPE_ACCT
    response_id: str = ""
    account_data: str = ""

    def to_bytes(self) -> bytes:
        """Serialize to fixed-width byte format matching COBOL layout."""
        return (
            self.response_type.ljust(REQUEST_TYPE_LEN)
            + self.response_id.ljust(REQUEST_ID_LEN)
            + self.account_data.ljust(ACCOUNT_DATA_LEN)
        ).encode("utf-8")

    @classmethod
    def from_bytes(cls, data: bytes) -> AccountResponse:
        """Deserialize from fixed-width byte format."""
        text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
        offset = 0
        response_type = text[offset : offset + REQUEST_TYPE_LEN].strip()
        offset += REQUEST_TYPE_LEN
        response_id = text[offset : offset + REQUEST_ID_LEN].strip()
        offset += REQUEST_ID_LEN
        account_data = text[offset : offset + ACCOUNT_DATA_LEN].strip()
        return cls(
            response_type=response_type,
            response_id=response_id,
            account_data=account_data,
        )


# ---------------------------------------------------------------------------
# Raw request parsing (matches COBOL REQUEST-MSG-COPY layout)
# ---------------------------------------------------------------------------
@dataclass
class RawRequestMessage:
    """Internal representation of the raw request message as read from the queue.

    This matches the COBOL ``REQUEST-MSG-COPY`` layout:
        10 WS-FUNC    PIC X(04).
        10 WS-KEY     PIC 9(11).
        10 WS-FILLER  PIC X(985).
    """

    function_code: str = ""
    key: str = ""

    @classmethod
    def from_bytes(cls, data: bytes) -> RawRequestMessage:
        """Parse from a raw MQ message buffer."""
        text = data.decode("utf-8") if isinstance(data, bytes) else str(data)
        function_code = text[0:4].strip()
        key = text[4:15].strip()
        return cls(function_code=function_code, key=key)
