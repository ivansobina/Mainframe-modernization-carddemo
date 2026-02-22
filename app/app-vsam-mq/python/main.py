"""
CardDemo MQ Integration Service - Main Entry Point.

This is the modernised Python equivalent of the COBOL/CICS/MQ module that
originally comprised two CICS transactions:

    CDRD (CODATE01) - System date inquiry via MQ
    CDRA (COACCT01) - Account details inquiry via MQ

Usage::

    # Run the date inquiry handler (equivalent to CDRD transaction)
    python main.py --handler date

    # Run the account inquiry handler (equivalent to CDRA transaction)
    python main.py --handler account

    # Populate sample account data (for testing)
    python main.py --seed

Environment variables for configuration (see config.py for full list):
    CARDDEMO_MQ_QUEUE_MANAGER   Queue manager name (default: QM1)
    CARDDEMO_MQ_HOST            MQ host (default: localhost)
    CARDDEMO_MQ_PORT            MQ port (default: 1414)
    CARDDEMO_MQ_CHANNEL         MQ channel (default: DEV.APP.SVRCONN)
    CARDDEMO_MQ_REQUEST_QUEUE   Request queue (default: CARDDEMO.REQUEST.QUEUE)
    CARDDEMO_ACCOUNT_DB         SQLite DB path (default: accounts.db)
    CARDDEMO_LOG_LEVEL          Logging level (default: INFO)
"""

from __future__ import annotations

import argparse
import logging
import sys

from config import AppConfig
from data_store import AccountDataStore
from handlers import AccountInquiryHandler, DateInquiryHandler
from mq_client import MQClient
from sample_data import seed_sample_accounts


def _configure_logging(level_name: str) -> None:
    """Set up root logger with a human-readable format."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CardDemo MQ Integration Service (Python refactor)",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--handler",
        choices=["date", "account"],
        help=(
            "Which transaction handler to run: "
            "'date' = CDRD/CODATE01 (system date inquiry), "
            "'account' = CDRA/COACCT01 (account inquiry)"
        ),
    )
    group.add_argument(
        "--seed",
        action="store_true",
        help="Populate the account database with sample data and exit",
    )
    return parser.parse_args()


def main() -> None:
    """Application entry point."""
    args = _parse_args()
    config = AppConfig()
    _configure_logging(config.log_level)

    logger = logging.getLogger("carddemo")

    # ------------------------------------------------------------------
    # Seed mode: populate sample data and exit
    # ------------------------------------------------------------------
    if args.seed:
        logger.info("Seeding account database at %s", config.account_db_path)
        store = AccountDataStore(config.account_db_path)
        try:
            count = seed_sample_accounts(store)
            logger.info("Seeded %d sample accounts", count)
        finally:
            store.close()
        return

    # ------------------------------------------------------------------
    # Handler mode: connect to MQ and process messages
    # ------------------------------------------------------------------
    mq_client = MQClient(config.mq)

    if args.handler == "date":
        logger.info("Starting Date Inquiry handler (CDRD / CODATE01)")
        mq_client.connect()
        handler = DateInquiryHandler(mq_client, config)
        processed = handler.run()
        logger.info("Date handler completed: %d messages processed", processed)

    elif args.handler == "account":
        logger.info("Starting Account Inquiry handler (CDRA / COACCT01)")
        store = AccountDataStore(config.account_db_path)
        try:
            mq_client.connect()
            handler = AccountInquiryHandler(mq_client, config, store)
            processed = handler.run()
            logger.info("Account handler completed: %d messages processed", processed)
        finally:
            store.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nShutdown requested. Exiting.")
        sys.exit(0)
    except Exception as exc:
        logging.getLogger("carddemo").critical("Fatal error: %s", exc, exc_info=True)
        sys.exit(1)
