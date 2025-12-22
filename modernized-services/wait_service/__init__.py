"""
Wait Service - Modernized WAITSTEP/COBSWAIT equivalent

This module provides controlled delays for batch processing synchronization,
replacing the original mainframe COBSWAIT COBOL program that was used in
WAITSTEP.jcl for introducing controlled delays in batch processing pipelines.
"""

from .wait_service import (
    WaitService,
    WaitResult,
    wait_step,
    parse_mainframe_time,
)

__all__ = [
    "WaitService",
    "WaitResult",
    "wait_step",
    "parse_mainframe_time",
]
