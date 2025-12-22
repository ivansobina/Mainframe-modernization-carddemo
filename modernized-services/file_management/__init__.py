"""
File Management Service - Modernized CLOSEFIL/OPENFIL equivalent

This module provides file state management for batch processing coordination,
replacing the original mainframe JCL jobs that used SDSF to send CEMT commands
to CICS for VSAM file management.
"""

from .file_manager import (
    FileManager,
    FileState,
    FileStatus,
    close_files_for_batch,
    open_files_after_batch,
)

__all__ = [
    "FileManager",
    "FileState",
    "FileStatus",
    "close_files_for_batch",
    "open_files_after_batch",
]
