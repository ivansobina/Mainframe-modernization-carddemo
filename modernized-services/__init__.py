"""
Modernized Services for CardDemo Mainframe Application

This package contains modernized Python implementations of the simplest
services from the CardDemo mainframe application. These services are
designed as entry points for mainframe modernization efforts.

Modules:
- file_management: Modernized CLOSEFIL/OPENFIL JCL jobs
- wait_service: Modernized WAITSTEP/COBSWAIT batch program
- mq_services: Modernized MQ integration services (CODATE01, COACCT01)

Original Mainframe Components:
1. CLOSEFIL.jcl / OPENFIL.jcl - VSAM file state management
2. WAITSTEP.jcl / COBSWAIT.cbl - Batch synchronization delays
3. CODATE01.cbl (CDRD) - System date inquiry via MQ
4. COACCT01.cbl (CDRA) - Account details inquiry via MQ
"""

__version__ = "1.0.0"
__author__ = "CardDemo Modernization Team"

from .file_management import (
    FileManager,
    FileState,
    FileStatus,
    close_files_for_batch,
    open_files_after_batch,
)

from .wait_service import (
    WaitService,
    WaitResult,
    wait_step,
    parse_mainframe_time,
)

from .mq_services import (
    DateService,
    DateRequest,
    DateResponse,
    AccountService,
    AccountRequest,
    AccountResponse,
    AccountData,
)

__all__ = [
    # File Management
    "FileManager",
    "FileState",
    "FileStatus",
    "close_files_for_batch",
    "open_files_after_batch",
    # Wait Service
    "WaitService",
    "WaitResult",
    "wait_step",
    "parse_mainframe_time",
    # MQ Services
    "DateService",
    "DateRequest",
    "DateResponse",
    "AccountService",
    "AccountRequest",
    "AccountResponse",
    "AccountData",
]
