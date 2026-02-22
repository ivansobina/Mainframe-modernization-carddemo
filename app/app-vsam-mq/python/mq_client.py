"""
IBM MQ client wrapper for the CardDemo MQ Integration Service.

This module encapsulates all MQ operations (connect, open, get, put, close)
and maps directly to the COBOL MQ API calls in CODATE01.cbl and COACCT01.cbl.

Original COBOL procedure mapping:
    2100-OPEN-ERROR-QUEUE   -> MQClient.open_error_queue()
    2300-OPEN-INPUT-QUEUE   -> MQClient.open_input_queue()
    2400-OPEN-OUTPUT-QUEUE  -> MQClient.open_output_queue()
    3000-GET-REQUEST        -> MQClient.get_message()
    4100-PUT-REPLY          -> MQClient.put_message()
    9000-ERROR              -> MQClient.put_error_message()
    5000-CLOSE-INPUT-QUEUE  -> MQClient.close() (input)
    5100-CLOSE-OUTPUT-QUEUE -> MQClient.close() (output)
    5200-CLOSE-ERROR-QUEUE  -> MQClient.close() (error)
    8000-TERMINATION        -> MQClient.disconnect()
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pymqi

from config import MQConfig

logger = logging.getLogger(__name__)


@dataclass
class MQMessage:
    """Container for a message retrieved from or destined for an MQ queue.

    Preserves message ID and correlation ID for request/response correlation,
    mirroring the COBOL fields SAVE-MSGID, SAVE-CORELID, SAVE-REPLY2Q.
    """

    body: bytes = b""
    message_id: bytes = b""
    correlation_id: bytes = b""
    reply_to_queue: str = ""


class MQClientError(Exception):
    """Raised when an MQ operation fails."""

    def __init__(self, operation: str, reason_code: int, message: str = ""):
        self.operation = operation
        self.reason_code = reason_code
        super().__init__(
            f"MQ error in {operation}: reason_code={reason_code} {message}"
        )


@dataclass
class _QueueHandle:
    """Internal bookkeeping for an open queue."""

    name: str = ""
    handle: pymqi.Queue | None = None
    is_open: bool = False


class MQClient:
    """High-level MQ client that mirrors the COBOL queue lifecycle.

    Usage::

        client = MQClient(config)
        client.connect()
        client.open_input_queue("CARDDEMO.REQUEST.QUEUE")
        client.open_output_queue("CARD.DEMO.REPLY.DATE")
        client.open_error_queue("CARD.DEMO.ERROR")

        msg = client.get_message()
        if msg is not None:
            client.put_message(reply_body, msg.message_id, msg.correlation_id)

        client.disconnect()
    """

    def __init__(self, config: MQConfig) -> None:
        self._config = config
        self._qmgr: pymqi.QueueManager | None = None
        self._input_queue = _QueueHandle()
        self._output_queue = _QueueHandle()
        self._error_queue = _QueueHandle()

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------
    def connect(self) -> None:
        """Connect to the queue manager.

        Uses client connection (TCP) when host/port/channel are specified,
        otherwise uses a local binding.
        """
        logger.info(
            "Connecting to queue manager %s at %s:%d channel=%s",
            self._config.queue_manager,
            self._config.host,
            self._config.port,
            self._config.channel,
        )
        try:
            conn_info = f"{self._config.host}({self._config.port})"
            if self._config.user:
                self._qmgr = pymqi.connect(
                    self._config.queue_manager,
                    self._config.channel,
                    conn_info,
                    self._config.user,
                    self._config.password,
                )
            else:
                self._qmgr = pymqi.connect(
                    self._config.queue_manager,
                    self._config.channel,
                    conn_info,
                )
            logger.info("Connected to queue manager %s", self._config.queue_manager)
        except pymqi.MQMIError as exc:
            raise MQClientError("CONNECT", exc.reason) from exc

    def disconnect(self) -> None:
        """Close all open queues and disconnect from the queue manager.

        Maps to COBOL ``8000-TERMINATION``.
        """
        for label, qh in [
            ("input", self._input_queue),
            ("output", self._output_queue),
            ("error", self._error_queue),
        ]:
            if qh.is_open and qh.handle is not None:
                try:
                    qh.handle.close()
                    logger.info("Closed %s queue: %s", label, qh.name)
                except pymqi.MQMIError as exc:
                    logger.warning(
                        "Error closing %s queue %s: reason=%d",
                        label,
                        qh.name,
                        exc.reason,
                    )
                finally:
                    qh.is_open = False
                    qh.handle = None

        if self._qmgr is not None:
            try:
                self._qmgr.disconnect()
                logger.info("Disconnected from queue manager")
            except pymqi.MQMIError as exc:
                logger.warning("Error disconnecting: reason=%d", exc.reason)
            finally:
                self._qmgr = None

    # ------------------------------------------------------------------
    # Queue open helpers  (map to 2100/2300/2400 paragraphs)
    # ------------------------------------------------------------------
    def _open_queue(
        self, queue_name: str, open_options: int, label: str
    ) -> pymqi.Queue:
        """Open a queue with the given options.

        Args:
            queue_name: MQ queue name.
            open_options: ``CMQC.MQOO_*`` flags.
            label: Human-readable label for logging/errors.

        Returns:
            An open :class:`pymqi.Queue` handle.
        """
        if self._qmgr is None:
            raise MQClientError(f"OPEN-{label}", 0, "Not connected to queue manager")

        logger.info("Opening %s queue: %s", label, queue_name)
        try:
            queue = pymqi.Queue(self._qmgr, queue_name, open_options)
            logger.info("Opened %s queue: %s", label, queue_name)
            return queue
        except pymqi.MQMIError as exc:
            raise MQClientError(f"OPEN-{label}", exc.reason) from exc

    def open_input_queue(self, queue_name: str) -> None:
        """Open the input (request) queue for GET processing.

        Maps to COBOL ``2300-OPEN-INPUT-QUEUE``.
        """
        open_opts = (
            pymqi.CMQC.MQOO_INPUT_SHARED
            | pymqi.CMQC.MQOO_FAIL_IF_QUIESCING
        )
        self._input_queue.name = queue_name
        self._input_queue.handle = self._open_queue(queue_name, open_opts, "INPUT")
        self._input_queue.is_open = True

    def open_output_queue(self, queue_name: str) -> None:
        """Open the output (reply) queue for PUT processing.

        Maps to COBOL ``2400-OPEN-OUTPUT-QUEUE``.
        """
        open_opts = (
            pymqi.CMQC.MQOO_OUTPUT
            | pymqi.CMQC.MQOO_FAIL_IF_QUIESCING
        )
        self._output_queue.name = queue_name
        self._output_queue.handle = self._open_queue(queue_name, open_opts, "OUTPUT")
        self._output_queue.is_open = True

    def open_error_queue(self, queue_name: str) -> None:
        """Open the error queue for PUT processing.

        Maps to COBOL ``2100-OPEN-ERROR-QUEUE``.
        """
        open_opts = (
            pymqi.CMQC.MQOO_OUTPUT
            | pymqi.CMQC.MQOO_FAIL_IF_QUIESCING
        )
        self._error_queue.name = queue_name
        self._error_queue.handle = self._open_queue(queue_name, open_opts, "ERROR")
        self._error_queue.is_open = True

    # ------------------------------------------------------------------
    # Message get/put  (map to 3000/4100/9000 paragraphs)
    # ------------------------------------------------------------------
    def get_message(self) -> MQMessage | None:
        """Retrieve a single message from the input queue.

        Waits up to ``wait_interval_ms`` (default 5000 ms, matching the COBOL
        ``MQGMO-WAITINTERVAL`` of 5000).

        Maps to COBOL ``3000-GET-REQUEST``.

        Returns:
            An :class:`MQMessage` if a message was available, or ``None``
            if the wait timed out (``MQRC_NO_MSG_AVAILABLE``).
        """
        if not self._input_queue.is_open or self._input_queue.handle is None:
            raise MQClientError("GET", 0, "Input queue not open")

        md = pymqi.MD()
        gmo = pymqi.GMO()
        gmo.Options = (
            pymqi.CMQC.MQGMO_SYNCPOINT
            | pymqi.CMQC.MQGMO_FAIL_IF_QUIESCING
            | pymqi.CMQC.MQGMO_CONVERT
            | pymqi.CMQC.MQGMO_WAIT
        )
        gmo.WaitInterval = self._config.wait_interval_ms

        try:
            body = self._input_queue.handle.get(self._config.buffer_size, md, gmo)
            logger.debug("Received message (len=%d)", len(body))
            return MQMessage(
                body=body,
                message_id=md.MsgId,
                correlation_id=md.CorrelId,
                reply_to_queue=md.ReplyToQ.decode("utf-8").strip()
                if isinstance(md.ReplyToQ, bytes)
                else str(md.ReplyToQ).strip(),
            )
        except pymqi.MQMIError as exc:
            if exc.reason == pymqi.CMQC.MQRC_NO_MSG_AVAILABLE:
                logger.debug("No more messages available")
                return None
            raise MQClientError("GET", exc.reason) from exc

    def put_message(
        self,
        body: bytes,
        message_id: bytes = b"",
        correlation_id: bytes = b"",
    ) -> None:
        """Put a reply message on the output queue.

        Preserves message ID and correlation ID for request/response
        correlation, matching the COBOL ``4100-PUT-REPLY`` paragraph.

        Maps to COBOL ``4100-PUT-REPLY``.
        """
        if not self._output_queue.is_open or self._output_queue.handle is None:
            raise MQClientError("PUT", 0, "Output queue not open")

        md = pymqi.MD()
        md.MsgId = message_id if message_id else pymqi.CMQC.MQMI_NONE
        md.CorrelId = correlation_id if correlation_id else pymqi.CMQC.MQCI_NONE
        md.Format = pymqi.CMQC.MQFMT_STRING

        pmo = pymqi.PMO()
        pmo.Options = (
            pymqi.CMQC.MQPMO_SYNCPOINT
            | pymqi.CMQC.MQPMO_FAIL_IF_QUIESCING
        )

        try:
            self._output_queue.handle.put(body, md, pmo)
            logger.debug(
                "Put reply message (len=%d) to %s",
                len(body),
                self._output_queue.name,
            )
        except pymqi.MQMIError as exc:
            raise MQClientError("PUT-REPLY", exc.reason) from exc

    def put_error_message(self, error_text: str) -> None:
        """Put an error message on the error queue.

        Maps to COBOL ``9000-ERROR``.
        """
        if not self._error_queue.is_open or self._error_queue.handle is None:
            logger.error("Error queue not open; cannot send error: %s", error_text)
            return

        md = pymqi.MD()
        md.Format = pymqi.CMQC.MQFMT_STRING

        pmo = pymqi.PMO()
        pmo.Options = (
            pymqi.CMQC.MQPMO_SYNCPOINT
            | pymqi.CMQC.MQPMO_FAIL_IF_QUIESCING
        )

        try:
            self._error_queue.handle.put(
                error_text.encode("utf-8"),
                md,
                pmo,
            )
            logger.info("Error message sent to %s", self._error_queue.name)
        except pymqi.MQMIError as exc:
            logger.error(
                "Failed to put error message on %s: reason=%d",
                self._error_queue.name,
                exc.reason,
            )

    # ------------------------------------------------------------------
    # Properties for introspection
    # ------------------------------------------------------------------
    @property
    def is_connected(self) -> bool:
        """Return True if connected to the queue manager."""
        return self._qmgr is not None

    @property
    def input_queue_open(self) -> bool:
        return self._input_queue.is_open

    @property
    def output_queue_open(self) -> bool:
        return self._output_queue.is_open

    @property
    def error_queue_open(self) -> bool:
        return self._error_queue.is_open
