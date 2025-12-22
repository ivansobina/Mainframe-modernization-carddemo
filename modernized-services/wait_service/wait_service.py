"""
Wait Service - Modernized equivalent of WAITSTEP.jcl and COBSWAIT.cbl

Original Mainframe Functionality:
- WAITSTEP.jcl: Executes COBSWAIT program with a time parameter
- COBSWAIT.cbl: Accepts time in centiseconds and calls MVSWAIT to pause execution

The original COBOL program:
    ACCEPT PARM-VALUE FROM SYSIN.
    MOVE PARM-VALUE TO MVSWAIT-TIME.
    CALL 'MVSWAIT' USING MVSWAIT-TIME.
    STOP RUN.

Where PARM-VALUE is in centiseconds (e.g., 00003600 = 36 seconds)

Modernized Implementation:
This service provides controlled delays for batch processing synchronization.
It can be used as a standalone script or imported as a module.
"""

import logging
import time
import signal
import sys
from datetime import datetime
from typing import Optional, Callable
from dataclasses import dataclass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class WaitResult:
    """Result of a wait operation"""
    requested_duration_centiseconds: int
    requested_duration_seconds: float
    actual_duration_seconds: float
    start_time: str
    end_time: str
    interrupted: bool
    interrupt_reason: Optional[str]


class WaitService:
    """
    Provides controlled delays for batch processing synchronization.
    
    This is the modernized equivalent of the COBSWAIT COBOL program
    that was used in WAITSTEP.jcl for introducing controlled delays
    in batch processing pipelines.
    """
    
    def __init__(self, allow_interrupt: bool = True):
        """
        Initialize the wait service.
        
        Args:
            allow_interrupt: If True, allows the wait to be interrupted by signals
        """
        self.allow_interrupt = allow_interrupt
        self._interrupted = False
        self._interrupt_reason: Optional[str] = None
        
        if allow_interrupt:
            signal.signal(signal.SIGINT, self._handle_interrupt)
            signal.signal(signal.SIGTERM, self._handle_interrupt)
    
    def _handle_interrupt(self, signum: int, frame) -> None:
        """Handle interrupt signals"""
        self._interrupted = True
        signal_name = signal.Signals(signum).name
        self._interrupt_reason = f"Received {signal_name}"
        logger.warning(f"Wait interrupted: {self._interrupt_reason}")
    
    def wait_centiseconds(
        self,
        centiseconds: int,
        progress_callback: Optional[Callable[[float], None]] = None
    ) -> WaitResult:
        """
        Wait for the specified duration in centiseconds.
        
        This method mirrors the original COBSWAIT behavior where time
        was specified in centiseconds (1/100th of a second).
        
        Args:
            centiseconds: Duration to wait in centiseconds (e.g., 3600 = 36 seconds)
            progress_callback: Optional callback function called with progress (0.0 to 1.0)
            
        Returns:
            WaitResult with details about the wait operation
        """
        seconds = centiseconds / 100.0
        return self.wait_seconds(seconds, progress_callback)
    
    def wait_seconds(
        self,
        seconds: float,
        progress_callback: Optional[Callable[[float], None]] = None
    ) -> WaitResult:
        """
        Wait for the specified duration in seconds.
        
        Args:
            seconds: Duration to wait in seconds
            progress_callback: Optional callback function called with progress (0.0 to 1.0)
            
        Returns:
            WaitResult with details about the wait operation
        """
        self._interrupted = False
        self._interrupt_reason = None
        
        centiseconds = int(seconds * 100)
        start_time = datetime.utcnow()
        start_timestamp = start_time.isoformat()
        
        logger.info(f"Starting wait: {seconds:.2f} seconds ({centiseconds} centiseconds)")
        
        elapsed = 0.0
        interval = min(0.1, seconds / 100) if seconds > 0 else 0
        
        while elapsed < seconds and not self._interrupted:
            sleep_time = min(interval, seconds - elapsed)
            time.sleep(sleep_time)
            elapsed += sleep_time
            
            if progress_callback and seconds > 0:
                progress = min(elapsed / seconds, 1.0)
                progress_callback(progress)
        
        end_time = datetime.utcnow()
        actual_duration = (end_time - start_time).total_seconds()
        
        result = WaitResult(
            requested_duration_centiseconds=centiseconds,
            requested_duration_seconds=seconds,
            actual_duration_seconds=actual_duration,
            start_time=start_timestamp,
            end_time=end_time.isoformat(),
            interrupted=self._interrupted,
            interrupt_reason=self._interrupt_reason
        )
        
        if self._interrupted:
            logger.warning(
                f"Wait interrupted after {actual_duration:.2f}s "
                f"(requested: {seconds:.2f}s)"
            )
        else:
            logger.info(
                f"Wait completed: {actual_duration:.2f}s "
                f"(requested: {seconds:.2f}s)"
            )
        
        return result


def wait_step(centiseconds: int) -> int:
    """
    CLI function to perform a wait step.
    Equivalent to running WAITSTEP.jcl with COBSWAIT program.
    
    The original JCL specified:
        //WAIT EXEC PGM=COBSWAIT
        //SYSIN DD *
        00003600      VALUE IN CENTISECONDS
    
    Args:
        centiseconds: Duration to wait in centiseconds
        
    Returns:
        0 on success, 1 on interruption
    """
    service = WaitService()
    
    def progress_callback(progress: float) -> None:
        """Print progress indicator"""
        bar_length = 40
        filled = int(bar_length * progress)
        bar = '=' * filled + '-' * (bar_length - filled)
        print(f"\rProgress: [{bar}] {progress*100:.1f}%", end='', flush=True)
    
    result = service.wait_centiseconds(centiseconds, progress_callback)
    print()
    
    if result.interrupted:
        logger.warning(f"Wait step interrupted: {result.interrupt_reason}")
        return 1
    
    logger.info("Wait step completed successfully")
    return 0


def parse_mainframe_time(time_str: str) -> int:
    """
    Parse a mainframe-style time string to centiseconds.
    
    The original COBSWAIT accepted an 8-character numeric string
    representing centiseconds (e.g., "00003600" = 36 seconds).
    
    Args:
        time_str: Time string in centiseconds format
        
    Returns:
        Integer value in centiseconds
        
    Raises:
        ValueError: If the time string is invalid
    """
    time_str = time_str.strip()
    
    if not time_str.isdigit():
        raise ValueError(f"Invalid time format: {time_str}. Expected numeric string.")
    
    return int(time_str)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Wait Service - Modernized WAITSTEP/COBSWAIT equivalent"
    )
    parser.add_argument(
        "time",
        help="Wait duration. Can be in centiseconds (e.g., '3600' or '00003600') "
             "or with suffix: '36s' for seconds, '1m' for minutes"
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable progress bar"
    )
    
    args = parser.parse_args()
    
    time_str = args.time.strip().lower()
    
    if time_str.endswith('s'):
        seconds = float(time_str[:-1])
        centiseconds = int(seconds * 100)
    elif time_str.endswith('m'):
        minutes = float(time_str[:-1])
        centiseconds = int(minutes * 60 * 100)
    else:
        centiseconds = parse_mainframe_time(time_str)
    
    service = WaitService()
    
    if args.no_progress:
        result = service.wait_centiseconds(centiseconds)
    else:
        def progress_callback(progress: float) -> None:
            bar_length = 40
            filled = int(bar_length * progress)
            bar = '=' * filled + '-' * (bar_length - filled)
            print(f"\rProgress: [{bar}] {progress*100:.1f}%", end='', flush=True)
        
        result = service.wait_centiseconds(centiseconds, progress_callback)
        print()
    
    print(f"\nWait Summary:")
    print(f"  Requested: {result.requested_duration_seconds:.2f} seconds")
    print(f"  Actual: {result.actual_duration_seconds:.2f} seconds")
    print(f"  Start: {result.start_time}")
    print(f"  End: {result.end_time}")
    
    if result.interrupted:
        print(f"  Status: INTERRUPTED ({result.interrupt_reason})")
        sys.exit(1)
    else:
        print(f"  Status: COMPLETED")
        sys.exit(0)
