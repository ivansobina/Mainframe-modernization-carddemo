"""
Transaction handlers for the CardDemo MQ Integration Service.

Each handler class corresponds to a COBOL program / CICS transaction:

    DateInquiryHandler  -> CODATE01.cbl / CDRD transaction
    AccountInquiryHandler -> COACCT01.cbl / CDRA transaction

The handlers implement the ``4000-PROCESS-REQUEST-REPLY`` paragraph logic
from each COBOL program.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from config import AppConfig
from data_store import AccountDataStore
from messages import FUNCTION_INQUIRE_ACCOUNT, RawRequestMessage
from mq_client import MQClient, MQClientError, MQMessage

logger = logging.getLogger(__name__)


class DateInquiryHandler:
    """Handle the CDRD (Date Inquiry) transaction.

    Maps to COBOL program ``CODATE01``.

    Flow (mirrors COBOL ``1000-CONTROL`` through ``4000-PROCESS-REQUEST-REPLY``):
        1. Open error, input, and output queues
        2. Loop: get request message from input queue
        3. For each request, get the current system date/time
        4. Format and put the reply message to the output queue
        5. Close all queues on completion or error
    """

    def __init__(self, mq_client: MQClient, config: AppConfig) -> None:
        self._mq = mq_client
        self._config = config

    def run(self) -> int:
        """Execute the date inquiry processing loop.

        Returns:
            Number of messages processed.
        """
        msg_count = 0
        try:
            # Open queues (maps to 2100, 2300, 2400 paragraphs)
            self._mq.open_error_queue(self._config.mq.error_queue)
            self._mq.open_input_queue(self._config.mq.request_queue)
            self._mq.open_output_queue(self._config.mq.date_reply_queue)

            # Process messages until no more available
            while True:
                message = self._mq.get_message()
                if message is None:
                    logger.info("No more messages; processed %d", msg_count)
                    break

                self._process_request(message)
                msg_count += 1

        except MQClientError as exc:
            logger.error("MQ error during date inquiry: %s", exc)
            self._mq.put_error_message(str(exc))
        finally:
            self._mq.disconnect()

        return msg_count

    def _process_request(self, message: MQMessage) -> None:
        """Process a single date inquiry request.

        Maps to COBOL ``4000-PROCESS-REQUEST-REPLY`` in CODATE01.cbl.

        The original COBOL uses ``EXEC CICS ASKTIME`` and ``EXEC CICS FORMATTIME``
        to obtain and format the system date and time.  Here we use Python's
        :mod:`datetime` module.
        """
        now = datetime.now(tz=timezone.utc)
        date_str = now.strftime("%m-%d-%Y")  # MM-DD-YYYY matching COBOL MMDDYYYY with DATESEP('-')
        time_str = now.strftime("%H:%M:%S")  # HH:MM:SS matching COBOL TIME with TIMESEP

        # Build reply matching COBOL STRING layout:
        #   'SYSTEM DATE : ' WS-MMDDYYYY 'SYSTEM TIME : ' WS-TIME
        reply_body = f"SYSTEM DATE : {date_str}SYSTEM TIME : {time_str}"

        logger.info("Date inquiry reply: %s", reply_body)

        self._mq.put_message(
            reply_body.encode("utf-8"),
            message_id=message.message_id,
            correlation_id=message.correlation_id,
        )


class AccountInquiryHandler:
    """Handle the CDRA (Account Inquiry) transaction.

    Maps to COBOL program ``COACCT01``.

    Flow (mirrors COBOL ``1000-CONTROL`` through ``4000-PROCESS-REQUEST-REPLY``):
        1. Open error, input, and output queues
        2. Loop: get request message from input queue
        3. Parse the request (function code + account key)
        4. If function='INQA' and key > 0, read account from data store
        5. Format and put the reply (or error reply) to the output queue
        6. Close all queues on completion or error
    """

    def __init__(
        self,
        mq_client: MQClient,
        config: AppConfig,
        data_store: AccountDataStore,
    ) -> None:
        self._mq = mq_client
        self._config = config
        self._data_store = data_store

    def run(self) -> int:
        """Execute the account inquiry processing loop.

        Returns:
            Number of messages processed.
        """
        msg_count = 0
        try:
            # Open queues (maps to 2100, 2300, 2400 paragraphs)
            self._mq.open_error_queue(self._config.mq.error_queue)
            self._mq.open_input_queue(self._config.mq.request_queue)
            self._mq.open_output_queue(self._config.mq.acct_reply_queue)

            # Process messages until no more available
            while True:
                message = self._mq.get_message()
                if message is None:
                    logger.info("No more messages; processed %d", msg_count)
                    break

                self._process_request(message)
                msg_count += 1

        except MQClientError as exc:
            logger.error("MQ error during account inquiry: %s", exc)
            self._mq.put_error_message(str(exc))
        finally:
            self._mq.disconnect()

        return msg_count

    def _process_request(self, message: MQMessage) -> None:
        """Process a single account inquiry request.

        Maps to COBOL ``4000-PROCESS-REQUEST-REPLY`` in COACCT01.cbl.

        The original COBOL parses the request using ``REQUEST-MSG-COPY``:
            WS-FUNC  PIC X(04)  -> function code ('INQA')
            WS-KEY   PIC 9(11)  -> account number

        Then reads the account from VSAM and builds a labelled response.
        """
        raw = RawRequestMessage.from_bytes(message.body)
        logger.info(
            "Account inquiry: function=%s key=%s",
            raw.function_code,
            raw.key,
        )

        # Validate function code and key (maps to COBOL IF WS-FUNC = 'INQA' AND WS-KEY > ZEROES)
        if raw.function_code == FUNCTION_INQUIRE_ACCOUNT and raw.key.lstrip("0"):
            account = self._data_store.get_account(raw.key)

            if account is not None:
                # Normal response (DFHRESP(NORMAL))
                reply_body = account.format_response()
                logger.info("Account found: %s", raw.key)
            else:
                # Not found (DFHRESP(NOTFND))
                reply_body = f"INVALID REQUEST PARAMETERS ACCT ID : {raw.key}"
                logger.warning("Account not found: %s", raw.key)
        else:
            # Invalid function or zero key
            reply_body = (
                f"INVALID REQUEST PARAMETERS "
                f"ACCT ID : {raw.key}"
                f"FUNCTION : {raw.function_code}"
            )
            logger.warning(
                "Invalid request: function=%s key=%s",
                raw.function_code,
                raw.key,
            )

        self._mq.put_message(
            reply_body.encode("utf-8"),
            message_id=message.message_id,
            correlation_id=message.correlation_id,
        )
