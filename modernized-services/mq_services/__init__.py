"""
MQ Services - Modernized equivalents of CODATE01 and COACCT01

This module provides REST API services that replace the original MQ-based
request/response patterns used in the CardDemo application.

Original Components:
- CODATE01 (CDRD transaction): System date inquiry via MQ
- COACCT01 (CDRA transaction): Account details inquiry via MQ

Modernized Implementation:
- DateService: REST API for system date inquiry
- AccountService: REST API for account details inquiry
"""

from .date_service import (
    DateService,
    DateRequest,
    DateResponse,
    create_fastapi_app as create_date_app,
)

from .account_service import (
    AccountService,
    AccountRequest,
    AccountResponse,
    AccountData,
    create_fastapi_app as create_account_app,
)

__all__ = [
    "DateService",
    "DateRequest",
    "DateResponse",
    "create_date_app",
    "AccountService",
    "AccountRequest",
    "AccountResponse",
    "AccountData",
    "create_account_app",
]
