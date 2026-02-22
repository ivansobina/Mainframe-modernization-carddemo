# CardDemo MQ Integration Service - Python Refactor

This directory contains the modernised Python implementation of the **Account Extractions using MQ and VSAM** module, originally written in COBOL/CICS/MQ.

## Overview

The original COBOL module consisted of two CICS transactions that demonstrated MQ integration patterns. This Python refactor preserves the same message formats, integration patterns, and functional behaviour while replacing:

| Original (Mainframe)        | Refactored (Python)                |
|:----------------------------|:-----------------------------------|
| COBOL V6.3                  | Python 3.10+                       |
| CICS transactions           | CLI-driven handlers                |
| IBM MQ (COBOL API)          | IBM MQ (`pymqi` client library)    |
| VSAM KSDS files (`ACCTDAT`) | SQLite database                    |
| CICS ASKTIME/FORMATTIME     | Python `datetime` module           |
| Copybooks (CVACT01Y, CMQ*)  | Python dataclasses                 |

## Architecture

```
python/
├── main.py          # Application entry point (CLI)
├── config.py        # Configuration via environment variables
├── messages.py      # Message format dataclasses (replaces COBOL copybooks)
├── mq_client.py     # MQ connection and queue operations
├── data_store.py    # SQLite account data store (replaces VSAM)
├── handlers.py      # Transaction handlers (CDRD, CDRA)
├── sample_data.py   # Script to populate sample account data
├── pyproject.toml   # Project metadata and dependencies
└── README.md        # This file
```

## COBOL-to-Python Mapping

### Transactions

| Transaction | COBOL Program | Python Handler           | Description                     |
|:------------|:--------------|:-------------------------|:--------------------------------|
| CDRD        | CODATE01.cbl  | `DateInquiryHandler`     | Inquire system date via MQ      |
| CDRA        | COACCT01.cbl  | `AccountInquiryHandler`  | Inquire account details via MQ  |

### COBOL Paragraphs to Python Methods

#### CODATE01 (Date Inquiry)

| COBOL Paragraph               | Python Method / Class                        |
|:------------------------------|:---------------------------------------------|
| `1000-CONTROL`                | `DateInquiryHandler.run()`                   |
| `2100-OPEN-ERROR-QUEUE`       | `MQClient.open_error_queue()`                |
| `2300-OPEN-INPUT-QUEUE`       | `MQClient.open_input_queue()`                |
| `2400-OPEN-OUTPUT-QUEUE`      | `MQClient.open_output_queue()`               |
| `3000-GET-REQUEST`            | `MQClient.get_message()`                     |
| `4000-MAIN-PROCESS`           | While loop in `DateInquiryHandler.run()`     |
| `4000-PROCESS-REQUEST-REPLY`  | `DateInquiryHandler._process_request()`      |
| `4100-PUT-REPLY`              | `MQClient.put_message()`                     |
| `5000-CLOSE-INPUT-QUEUE`      | `MQClient.disconnect()` (closes all queues)  |
| `5100-CLOSE-OUTPUT-QUEUE`     | `MQClient.disconnect()`                      |
| `5200-CLOSE-ERROR-QUEUE`      | `MQClient.disconnect()`                      |
| `8000-TERMINATION`            | `MQClient.disconnect()`                      |
| `9000-ERROR`                  | `MQClient.put_error_message()`               |

#### COACCT01 (Account Inquiry)

| COBOL Paragraph               | Python Method / Class                          |
|:------------------------------|:-----------------------------------------------|
| `1000-CONTROL`                | `AccountInquiryHandler.run()`                  |
| `4000-PROCESS-REQUEST-REPLY`  | `AccountInquiryHandler._process_request()`     |
| `EXEC CICS READ DATASET`     | `AccountDataStore.get_account()`               |
| `WS-ACCT-RESPONSE` assembly  | `AccountRecord.format_response()`              |
| (All MQ paragraphs)          | (Same as CODATE01 mapping above)               |

### Message Formats

The message formats are preserved exactly as defined in the original COBOL:

| COBOL Structure       | Python Class      | Fields                                    |
|:----------------------|:------------------|:------------------------------------------|
| `DATE-REQUEST-MSG`    | `DateRequest`     | request_type(4), request_id(8)            |
| `DATE-RESPONSE-MSG`   | `DateResponse`    | response_type(4), response_id(8), system_date(10) |
| `ACCT-REQUEST-MSG`    | `AccountRequest`  | request_type(4), request_id(8), account_number(11) |
| `ACCT-RESPONSE-MSG`   | `AccountResponse` | response_type(4), response_id(8), account_data(300) |
| `REQUEST-MSG-COPY`    | `RawRequestMessage` | function_code(4), key(11)               |

### Data Store (VSAM to SQLite)

The VSAM `ACCTDAT` file is replaced by a SQLite database. The `AccountRecord` dataclass mirrors the COBOL copybook `CVACT01Y.cpy`:

| COBOL Field (CVACT01Y)       | Python Field              | Type          |
|:-----------------------------|:--------------------------|:--------------|
| `ACCT-ID` PIC 9(11)         | `acct_id`                 | `str`         |
| `ACCT-ACTIVE-STATUS` PIC X  | `active_status`           | `str`         |
| `ACCT-CURR-BAL` S9(10)V99   | `curr_bal`                | `Decimal`     |
| `ACCT-CREDIT-LIMIT` S9(10)V99 | `credit_limit`          | `Decimal`     |
| `ACCT-CASH-CREDIT-LIMIT`    | `cash_credit_limit`       | `Decimal`     |
| `ACCT-OPEN-DATE` PIC X(10)  | `open_date`               | `str`         |
| `ACCT-EXPIRAION-DATE` X(10) | `expiration_date`         | `str`         |
| `ACCT-REISSUE-DATE` X(10)   | `reissue_date`            | `str`         |
| `ACCT-CURR-CYC-CREDIT`      | `curr_cyc_credit`         | `Decimal`     |
| `ACCT-CURR-CYC-DEBIT`       | `curr_cyc_debit`          | `Decimal`     |
| `ACCT-ADDR-ZIP` PIC X(10)   | `addr_zip`                | `str`         |
| `ACCT-GROUP-ID` PIC X(10)   | `group_id`                | `str`         |

### Queue Names

| Purpose         | Original COBOL Literal         | Default Configuration                  |
|:----------------|:-------------------------------|:---------------------------------------|
| Request queue   | (CICS trigger queue)           | `CARDDEMO.REQUEST.QUEUE`              |
| Date reply      | `'CARD.DEMO.REPLY.DATE'`      | `CARD.DEMO.REPLY.DATE`               |
| Account reply   | `'CARD.DEMO.REPLY.ACCT'`      | `CARD.DEMO.REPLY.ACCT`               |
| Error queue     | `'CARD.DEMO.ERROR'`           | `CARD.DEMO.ERROR`                     |

### Integration Patterns Preserved

1. **Request/Response**: Synchronous request/response over asynchronous MQ (get from request queue, put to reply queue)
2. **Message Correlation**: Message ID and correlation ID are preserved from request to response, matching COBOL `SAVE-MSGID`/`SAVE-CORELID` logic
3. **Data Extraction**: Account data read from SQLite (replacing VSAM) and formatted as labelled text for MQ transmission
4. **Error Handling**: Errors are sent to a dedicated error queue (`CARD.DEMO.ERROR`), mirroring the COBOL `9000-ERROR` paragraph

## Dependencies

### Runtime
- **Python 3.10+**
- **pymqi** >= 1.12.10 - IBM MQ client library for Python
- **IBM MQ Client** libraries installed on the system (required by pymqi)

### Development
- **ruff** - Linting and formatting
- **mypy** - Static type checking
- **pytest** - Testing

## Setup

### 1. Install IBM MQ Client

Follow the [IBM MQ client installation guide](https://www.ibm.com/docs/en/ibm-mq/9.3?topic=installing-mq-client) for your platform.

On Ubuntu/Debian:
```bash
# Download and install IBM MQ redistributable client
# See: https://ibm.biz/mq93redistclients
```

### 2. Install Python Dependencies

```bash
cd app/app-vsam-mq/python

# Using pip
pip install pymqi

# Or install the project with dev dependencies
pip install -e ".[dev]"
```

### 3. Configure MQ Queues

Create the required queues on your MQ queue manager:

```
DEFINE QLOCAL('CARDDEMO.REQUEST.QUEUE') REPLACE
DEFINE QLOCAL('CARD.DEMO.REPLY.DATE') REPLACE
DEFINE QLOCAL('CARD.DEMO.REPLY.ACCT') REPLACE
DEFINE QLOCAL('CARD.DEMO.ERROR') REPLACE
```

### 4. Seed Sample Data

```bash
python main.py --seed
```

This creates an `accounts.db` SQLite database with 5 sample accounts.

### 5. Configure Environment

Set environment variables to match your MQ setup:

```bash
export CARDDEMO_MQ_QUEUE_MANAGER="QM1"
export CARDDEMO_MQ_HOST="localhost"
export CARDDEMO_MQ_PORT="1414"
export CARDDEMO_MQ_CHANNEL="DEV.APP.SVRCONN"
export CARDDEMO_LOG_LEVEL="INFO"
```

See `config.py` for the full list of configurable options.

## Running the Service

### Date Inquiry (CDRD equivalent)

```bash
python main.py --handler date
```

This starts the date inquiry handler which:
1. Connects to the MQ queue manager
2. Opens the request, reply, and error queues
3. Listens for date inquiry requests on `CARDDEMO.REQUEST.QUEUE`
4. For each request, returns the current system date and time to `CARD.DEMO.REPLY.DATE`
5. Exits when no more messages are available (after 5-second wait timeout)

### Account Inquiry (CDRA equivalent)

```bash
python main.py --handler account
```

This starts the account inquiry handler which:
1. Connects to the MQ queue manager
2. Opens the request, reply, and error queues
3. Listens for account inquiry requests on `CARDDEMO.REQUEST.QUEUE`
4. For each request with function code `INQA`, looks up the account in the SQLite database
5. Returns account details (or error message) to `CARD.DEMO.REPLY.ACCT`
6. Exits when no more messages are available (after 5-second wait timeout)

## Testing with MQ

To send a test date request message, use `amqsput` or any MQ client:

```bash
# Date request (first 4 chars = function, padded to buffer)
echo "DATE        " | amqsput CARDDEMO.REQUEST.QUEUE QM1

# Account request (4 chars function + 11 chars account ID)
echo "INQA00000000001" | amqsput CARDDEMO.REQUEST.QUEUE QM1
```

Then run the appropriate handler and check the reply queue:

```bash
# Read date reply
amqsget CARD.DEMO.REPLY.DATE QM1

# Read account reply
amqsget CARD.DEMO.REPLY.ACCT QM1
```
