"""
File Manager Service - Modernized equivalent of CLOSEFIL.jcl and OPENFIL.jcl

Original Mainframe Functionality:
- CLOSEFIL.jcl: Closes VSAM files in CICS region before batch processing
- OPENFIL.jcl: Opens VSAM files in CICS region after batch processing

Modernized Implementation:
This service manages file access states for batch processing coordination.
In a cloud environment, this translates to managing database connections,
file locks, or resource states to ensure exclusive access during batch operations.

Files managed (original VSAM files):
- TRANSACT: Transaction data
- CCXREF: Card cross-reference data
- ACCTDAT: Account data
- CXACAIX: Card cross-reference alternate index
- USRSEC: User security data
"""

import logging
import json
from datetime import datetime
from enum import Enum
from typing import Dict, Optional
from dataclasses import dataclass, asdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FileState(Enum):
    """File access states"""
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    UNKNOWN = "UNKNOWN"


@dataclass
class FileStatus:
    """Status information for a managed file"""
    name: str
    state: FileState
    last_modified: str
    modified_by: str
    description: str


class FileManager:
    """
    Manages file access states for batch processing coordination.
    
    This is the modernized equivalent of the CLOSEFIL and OPENFIL JCL jobs
    that used SDSF to send CEMT commands to CICS for file management.
    """
    
    MANAGED_FILES = {
        "TRANSACT": "Transaction data file (AWS.M2.CARDDEMO.TRANSACT.VSAM.KSDS)",
        "CCXREF": "Card cross-reference file (AWS.M2.CARDDEMO.CARDXREF.VSAM.KSDS)",
        "ACCTDAT": "Account data file (AWS.M2.CARDDEMO.ACCTDATA.VSAM.KSDS)",
        "CXACAIX": "Card cross-reference alternate index (AWS.M2.CARDDEMO.CARDXREF.VSAM.AIX)",
        "USRSEC": "User security file (AWS.M2.CARDDEMO.USRSEC.VSAM.KSDS)"
    }
    
    def __init__(self, state_file: Optional[str] = None):
        """
        Initialize the file manager.
        
        Args:
            state_file: Optional path to persist file states. If None, states
                       are kept in memory only.
        """
        self.state_file = state_file
        self._file_states: Dict[str, FileStatus] = {}
        self._initialize_files()
        
        if state_file:
            self._load_state()
    
    def _initialize_files(self) -> None:
        """Initialize all managed files with default OPEN state"""
        timestamp = datetime.utcnow().isoformat()
        for file_name, description in self.MANAGED_FILES.items():
            self._file_states[file_name] = FileStatus(
                name=file_name,
                state=FileState.OPEN,
                last_modified=timestamp,
                modified_by="SYSTEM",
                description=description
            )
    
    def _load_state(self) -> None:
        """Load file states from persistent storage"""
        if not self.state_file:
            return
        try:
            with open(self.state_file, 'r') as f:
                data = json.load(f)
                for file_name, status_data in data.items():
                    if file_name in self.MANAGED_FILES:
                        self._file_states[file_name] = FileStatus(
                            name=status_data['name'],
                            state=FileState(status_data['state']),
                            last_modified=status_data['last_modified'],
                            modified_by=status_data['modified_by'],
                            description=status_data['description']
                        )
            logger.info(f"Loaded file states from {self.state_file}")
        except FileNotFoundError:
            logger.info(f"State file {self.state_file} not found, using defaults")
        except Exception as e:
            logger.error(f"Error loading state file: {e}")
    
    def _save_state(self) -> None:
        """Save file states to persistent storage"""
        if not self.state_file:
            return
        try:
            data = {}
            for file_name, status in self._file_states.items():
                data[file_name] = {
                    'name': status.name,
                    'state': status.state.value,
                    'last_modified': status.last_modified,
                    'modified_by': status.modified_by,
                    'description': status.description
                }
            with open(self.state_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved file states to {self.state_file}")
        except Exception as e:
            logger.error(f"Error saving state file: {e}")
    
    def close_files(self, operator: str = "BATCH") -> Dict[str, bool]:
        """
        Close all managed files for batch processing.
        
        This is the modernized equivalent of CLOSEFIL.jcl which executed:
        - /F CICSAWSA,'CEMT SET FIL(TRANSACT) CLO'
        - /F CICSAWSA,'CEMT SET FIL(CCXREF) CLO'
        - /F CICSAWSA,'CEMT SET FIL(ACCTDAT) CLO'
        - /F CICSAWSA,'CEMT SET FIL(CXACAIX) CLO'
        - /F CICSAWSA,'CEMT SET FIL(USRSEC) CLO'
        
        Args:
            operator: Identifier for who is closing the files
            
        Returns:
            Dictionary mapping file names to success status
        """
        logger.info(f"Closing all files for batch processing (operator: {operator})")
        results = {}
        timestamp = datetime.utcnow().isoformat()
        
        for file_name in self.MANAGED_FILES:
            try:
                self._file_states[file_name].state = FileState.CLOSED
                self._file_states[file_name].last_modified = timestamp
                self._file_states[file_name].modified_by = operator
                results[file_name] = True
                logger.info(f"File {file_name} closed successfully")
            except Exception as e:
                logger.error(f"Error closing file {file_name}: {e}")
                results[file_name] = False
        
        self._save_state()
        return results
    
    def open_files(self, operator: str = "BATCH") -> Dict[str, bool]:
        """
        Open all managed files after batch processing.
        
        This is the modernized equivalent of OPENFIL.jcl which executed:
        - /F CICSAWSA,'CEMT SET FIL(TRANSACT) OPE'
        - /F CICSAWSA,'CEMT SET FIL(CCXREF) OPE'
        - /F CICSAWSA,'CEMT SET FIL(ACCTDAT) OPE'
        - /F CICSAWSA,'CEMT SET FIL(CXACAIX) OPE'
        - /F CICSAWSA,'CEMT SET FIL(USRSEC) OPE'
        
        Args:
            operator: Identifier for who is opening the files
            
        Returns:
            Dictionary mapping file names to success status
        """
        logger.info(f"Opening all files after batch processing (operator: {operator})")
        results = {}
        timestamp = datetime.utcnow().isoformat()
        
        for file_name in self.MANAGED_FILES:
            try:
                self._file_states[file_name].state = FileState.OPEN
                self._file_states[file_name].last_modified = timestamp
                self._file_states[file_name].modified_by = operator
                results[file_name] = True
                logger.info(f"File {file_name} opened successfully")
            except Exception as e:
                logger.error(f"Error opening file {file_name}: {e}")
                results[file_name] = False
        
        self._save_state()
        return results
    
    def get_file_status(self, file_name: str) -> Optional[FileStatus]:
        """
        Get the current status of a specific file.
        
        Args:
            file_name: Name of the file to check
            
        Returns:
            FileStatus object or None if file not found
        """
        return self._file_states.get(file_name)
    
    def get_all_statuses(self) -> Dict[str, FileStatus]:
        """
        Get the current status of all managed files.
        
        Returns:
            Dictionary mapping file names to FileStatus objects
        """
        return self._file_states.copy()
    
    def is_file_open(self, file_name: str) -> bool:
        """
        Check if a specific file is open.
        
        Args:
            file_name: Name of the file to check
            
        Returns:
            True if file is open, False otherwise
        """
        status = self._file_states.get(file_name)
        return status is not None and status.state == FileState.OPEN
    
    def are_all_files_closed(self) -> bool:
        """
        Check if all managed files are closed.
        
        Returns:
            True if all files are closed, False otherwise
        """
        return all(
            status.state == FileState.CLOSED 
            for status in self._file_states.values()
        )
    
    def are_all_files_open(self) -> bool:
        """
        Check if all managed files are open.
        
        Returns:
            True if all files are open, False otherwise
        """
        return all(
            status.state == FileState.OPEN 
            for status in self._file_states.values()
        )


def close_files_for_batch(state_file: Optional[str] = None, operator: str = "BATCH") -> int:
    """
    CLI function to close files for batch processing.
    Equivalent to running CLOSEFIL.jcl
    
    Args:
        state_file: Optional path to state file
        operator: Operator identifier
        
    Returns:
        0 on success, 1 on failure
    """
    manager = FileManager(state_file=state_file)
    results = manager.close_files(operator=operator)
    
    if all(results.values()):
        logger.info("All files closed successfully")
        return 0
    else:
        failed = [name for name, success in results.items() if not success]
        logger.error(f"Failed to close files: {failed}")
        return 1


def open_files_after_batch(state_file: Optional[str] = None, operator: str = "BATCH") -> int:
    """
    CLI function to open files after batch processing.
    Equivalent to running OPENFIL.jcl
    
    Args:
        state_file: Optional path to state file
        operator: Operator identifier
        
    Returns:
        0 on success, 1 on failure
    """
    manager = FileManager(state_file=state_file)
    results = manager.open_files(operator=operator)
    
    if all(results.values()):
        logger.info("All files opened successfully")
        return 0
    else:
        failed = [name for name, success in results.items() if not success]
        logger.error(f"Failed to open files: {failed}")
        return 1


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="File Manager - Modernized CLOSEFIL/OPENFIL equivalent"
    )
    parser.add_argument(
        "action",
        choices=["close", "open", "status"],
        help="Action to perform: close files, open files, or show status"
    )
    parser.add_argument(
        "--state-file",
        default=None,
        help="Path to state file for persistence"
    )
    parser.add_argument(
        "--operator",
        default="BATCH",
        help="Operator identifier (default: BATCH)"
    )
    
    args = parser.parse_args()
    
    if args.action == "close":
        exit_code = close_files_for_batch(
            state_file=args.state_file,
            operator=args.operator
        )
    elif args.action == "open":
        exit_code = open_files_after_batch(
            state_file=args.state_file,
            operator=args.operator
        )
    else:
        manager = FileManager(state_file=args.state_file)
        statuses = manager.get_all_statuses()
        print("\nFile Status Report")
        print("=" * 60)
        for name, status in statuses.items():
            print(f"\n{name}:")
            print(f"  State: {status.state.value}")
            print(f"  Last Modified: {status.last_modified}")
            print(f"  Modified By: {status.modified_by}")
            print(f"  Description: {status.description}")
        exit_code = 0
    
    exit(exit_code)
