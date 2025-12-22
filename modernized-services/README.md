# Modernized Services for CardDemo

This directory contains modernized Python implementations of the simplest services from the CardDemo mainframe application. These services serve as entry points for mainframe modernization efforts, demonstrating how legacy COBOL programs and JCL jobs can be refactored into modern, cloud-native services.

## Overview

The following mainframe components have been modernized:

| Original Component | Type | Modernized Service | Description |
|-------------------|------|-------------------|-------------|
| CLOSEFIL.jcl | JCL Job | file_management | Closes VSAM files in CICS for batch processing |
| OPENFIL.jcl | JCL Job | file_management | Opens VSAM files in CICS after batch processing |
| WAITSTEP.jcl + COBSWAIT.cbl | JCL + COBOL | wait_service | Introduces controlled delays for batch synchronization |
| CODATE01.cbl (CDRD) | CICS/MQ | mq_services/date_service | System date inquiry via MQ |
| COACCT01.cbl (CDRA) | CICS/MQ | mq_services/account_service | Account details inquiry via MQ |

## Directory Structure

```
modernized-services/
├── __init__.py              # Main package initialization
├── README.md                # This file
├── requirements.txt         # Python dependencies
├── file_management/         # CLOSEFIL/OPENFIL equivalent
│   ├── __init__.py
│   └── file_manager.py
├── wait_service/            # WAITSTEP/COBSWAIT equivalent
│   ├── __init__.py
│   └── wait_service.py
└── mq_services/             # MQ integration services
    ├── __init__.py
    ├── date_service.py      # CODATE01 equivalent
    └── account_service.py   # COACCT01 equivalent
```

## Installation

The core services require only Python 3.8+ with no external dependencies. For REST API functionality, install optional dependencies:

```bash
pip install fastapi uvicorn pydantic
```

## Usage

### File Management Service

The file management service replaces the CLOSEFIL and OPENFIL JCL jobs that used SDSF to send CEMT commands to CICS for VSAM file management.

**Command Line:**
```bash
# Close files for batch processing (equivalent to CLOSEFIL.jcl)
python -m modernized_services.file_management.file_manager close --operator BATCH

# Open files after batch processing (equivalent to OPENFIL.jcl)
python -m modernized_services.file_management.file_manager open --operator BATCH

# Check file status
python -m modernized_services.file_management.file_manager status
```

**Python API:**
```python
from modernized_services import FileManager, close_files_for_batch, open_files_after_batch

# Using the class
manager = FileManager(state_file="file_states.json")
results = manager.close_files(operator="BATCH")
# ... perform batch processing ...
results = manager.open_files(operator="BATCH")

# Using convenience functions
close_files_for_batch(state_file="file_states.json")
open_files_after_batch(state_file="file_states.json")
```

### Wait Service

The wait service replaces the WAITSTEP JCL job and COBSWAIT COBOL program that introduced controlled delays in batch processing pipelines.

**Command Line:**
```bash
# Wait for 36 seconds (3600 centiseconds, like original mainframe)
python -m modernized_services.wait_service.wait_service 3600

# Wait with human-readable format
python -m modernized_services.wait_service.wait_service 36s
python -m modernized_services.wait_service.wait_service 1m
```

**Python API:**
```python
from modernized_services import WaitService, wait_step

# Using the class
service = WaitService()
result = service.wait_centiseconds(3600)  # 36 seconds
result = service.wait_seconds(36)

# Using convenience function
exit_code = wait_step(3600)
```

### Date Service (MQ Replacement)

The date service replaces the CODATE01 COBOL program (CDRD transaction) that handled system date inquiries via MQ.

**Command Line:**
```bash
# Get system date
python -m modernized_services.mq_services.date_service

# Start REST API server
python -m modernized_services.mq_services.date_service --serve --port 8001
```

**REST API:**
```bash
# GET request
curl http://localhost:8001/api/v1/date

# POST request (simulating MQ message)
curl -X POST http://localhost:8001/api/v1/date \
  -H "Content-Type: application/json" \
  -d '{"request_type": "DATE", "request_id": "12345678"}'
```

**Python API:**
```python
from modernized_services import DateService

service = DateService()
response = service.get_system_date()
print(f"System Date: {response.system_date}")
```

### Account Service (MQ Replacement)

The account service replaces the COACCT01 COBOL program (CDRA transaction) that handled account inquiries via MQ.

**Command Line:**
```bash
# Look up an account
python -m modernized_services.mq_services.account_service --account 00000000001

# List all accounts
python -m modernized_services.mq_services.account_service --list

# Start REST API server
python -m modernized_services.mq_services.account_service --serve --port 8002
```

**REST API:**
```bash
# GET request
curl http://localhost:8002/api/v1/accounts/00000000001

# POST request (simulating MQ message)
curl -X POST http://localhost:8002/api/v1/accounts/inquiry \
  -H "Content-Type: application/json" \
  -d '{"request_type": "ACCT", "request_id": "12345678", "account_number": "00000000001"}'

# List all accounts
curl http://localhost:8002/api/v1/accounts
```

**Python API:**
```python
from modernized_services import AccountService

service = AccountService()
response = service.get_account("00000000001")
if response.success:
    print(f"Balance: ${response.account_data.current_balance:,.2f}")
```

## Mapping to Original Mainframe Components

### CLOSEFIL.jcl → file_manager.py

Original JCL used SDSF to send CEMT commands:
```jcl
//CLCIFIL EXEC PGM=SDSF
//ISFIN  DD *
 /F CICSAWSA,'CEMT SET FIL(TRANSACT ) CLO'
 /F CICSAWSA,'CEMT SET FIL(CCXREF ) CLO'
 ...
```

Modernized Python manages file states:
```python
manager = FileManager()
manager.close_files(operator="BATCH")
```

### COBSWAIT.cbl → wait_service.py

Original COBOL:
```cobol
ACCEPT PARM-VALUE FROM SYSIN.
MOVE PARM-VALUE TO MVSWAIT-TIME.
CALL 'MVSWAIT' USING MVSWAIT-TIME.
```

Modernized Python:
```python
service = WaitService()
service.wait_centiseconds(3600)  # 36 seconds
```

### CODATE01.cbl → date_service.py

Original COBOL used MQ for request/response:
```cobol
CALL 'MQGET' USING ...
EXEC CICS ASKTIME ABSTIME(WS-ABS-TIME) END-EXEC
CALL 'MQPUT' USING ...
```

Modernized Python uses REST API:
```python
service = DateService()
response = service.get_system_date()
```

### COACCT01.cbl → account_service.py

Original COBOL read from VSAM via MQ:
```cobol
CALL 'MQGET' USING ...
EXEC CICS READ FILE('ACCTDAT') INTO(ACCOUNT-RECORD) ...
CALL 'MQPUT' USING ...
```

Modernized Python uses REST API:
```python
service = AccountService()
response = service.get_account("00000000001")
```

## Integration with Batch Processing

These services can be integrated into modern batch processing pipelines:

```python
from modernized_services import (
    FileManager,
    WaitService,
    close_files_for_batch,
    open_files_after_batch
)

# Daily batch processing pipeline
def daily_batch_pipeline():
    # Step 1: Close files (CLOSEFIL equivalent)
    close_files_for_batch(operator="DAILY_BATCH")
    
    # Step 2: Run batch processing
    # ... your batch processing code ...
    
    # Step 3: Wait for synchronization (WAITSTEP equivalent)
    wait_service = WaitService()
    wait_service.wait_seconds(30)
    
    # Step 4: Open files (OPENFIL equivalent)
    open_files_after_batch(operator="DAILY_BATCH")
```

## Next Steps for Modernization

This Phase 1 refactoring covers the simplest services. Future phases should address:

1. **Phase 2**: Transaction processing services (POSTTRAN, CBTRN02C)
2. **Phase 3**: Interest calculation and statement generation (INTCALC, CREASTMT)
3. **Phase 4**: Authorization module (IMS-DB2-MQ integration)
4. **Phase 5**: Online CICS transactions (account view/update, card management)

## License

This modernization effort is part of the CardDemo application, licensed under the Apache License 2.0.
