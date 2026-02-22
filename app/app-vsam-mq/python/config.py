"""
Configuration management for the CardDemo MQ Integration Service.

Maps to the original COBOL configuration embedded in CODATE01.cbl and COACCT01.cbl,
including queue names, queue manager settings, and operational parameters.

Original COBOL references:
    - QMGR-NAME            -> MQ_QUEUE_MANAGER
    - INPUT-QUEUE-NAME      -> Set per-transaction at runtime
    - REPLY-QUEUE-NAME      -> DATE_REPLY_QUEUE / ACCT_REPLY_QUEUE
    - ERROR-QUEUE-NAME      -> ERROR_QUEUE
    - MQGMO-WAITINTERVAL    -> MQ_WAIT_INTERVAL_MS
    - LIT-ACCTFILENAME      -> ACCOUNT_DB_PATH (VSAM -> SQLite)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class MQConfig:
    """IBM MQ connection and queue configuration.

    All values can be overridden via environment variables prefixed with ``CARDDEMO_``.
    """

    # Queue manager connection
    queue_manager: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_MQ_QUEUE_MANAGER", "QM1")
    )
    host: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_MQ_HOST", "localhost")
    )
    port: int = field(
        default_factory=lambda: int(os.environ.get("CARDDEMO_MQ_PORT", "1414"))
    )
    channel: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_MQ_CHANNEL", "DEV.APP.SVRCONN")
    )

    # Queue names  (match original COBOL literals)
    request_queue: str = field(
        default_factory=lambda: os.environ.get(
            "CARDDEMO_MQ_REQUEST_QUEUE", "CARDDEMO.REQUEST.QUEUE"
        )
    )
    date_reply_queue: str = field(
        default_factory=lambda: os.environ.get(
            "CARDDEMO_MQ_DATE_REPLY_QUEUE", "CARD.DEMO.REPLY.DATE"
        )
    )
    acct_reply_queue: str = field(
        default_factory=lambda: os.environ.get(
            "CARDDEMO_MQ_ACCT_REPLY_QUEUE", "CARD.DEMO.REPLY.ACCT"
        )
    )
    error_queue: str = field(
        default_factory=lambda: os.environ.get(
            "CARDDEMO_MQ_ERROR_QUEUE", "CARD.DEMO.ERROR"
        )
    )

    # Operational settings
    wait_interval_ms: int = field(
        default_factory=lambda: int(
            os.environ.get("CARDDEMO_MQ_WAIT_INTERVAL_MS", "5000")
        )
    )
    buffer_size: int = field(
        default_factory=lambda: int(os.environ.get("CARDDEMO_MQ_BUFFER_SIZE", "1000"))
    )

    # Authentication (optional, for secured queue managers)
    user: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_MQ_USER", "")
    )
    password: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_MQ_PASSWORD", "")
    )


@dataclass(frozen=True)
class AppConfig:
    """Top-level application configuration."""

    mq: MQConfig = field(default_factory=MQConfig)

    # Path to SQLite database replacing VSAM ACCTDAT file
    account_db_path: str = field(
        default_factory=lambda: os.environ.get(
            "CARDDEMO_ACCOUNT_DB", "accounts.db"
        )
    )

    # Logging level
    log_level: str = field(
        default_factory=lambda: os.environ.get("CARDDEMO_LOG_LEVEL", "INFO")
    )
