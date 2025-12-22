"""
Account Service - Modernized equivalent of COACCT01.cbl (CDRA transaction)

Original Mainframe Functionality:
- COACCT01.cbl: CICS program that handles account details inquiry via MQ
- Transaction CDRA: Inquire account details via MQ request/response pattern

The original program:
1. Retrieves queue name from CICS
2. Opens input queue for GET processing
3. Opens output queue for PUT processing
4. Gets request message containing account number from input queue
5. Reads account data from VSAM file (ACCTDAT)
6. Sends account details to reply queue

Original COBOL data structures:
    01 REQUEST-MSG-COPY.
       10 WS-FUNC                      PIC X(04) VALUE SPACES.
       10 WS-KEY                       PIC 9(11) VALUE ZEROES.
       10 WS-FILLER                    PIC X(985) VALUE SPACES.

    01 WS-ACCT-RESPONSE.
       05  WS-ACCT-LBL                 PIC X(13) VALUE 'ACCOUNT ID : '.
       05  WS-ACCT-ID                  PIC 9(11) VALUE ZEROES.
       05  WS-STATUS-LBL               PIC X(17) VALUE 'ACCOUNT STATUS : '.
       05  WS-ACCT-ACTIVE-STATUS       PIC X(01) VALUE SPACES.
       ... (additional fields)

Modernized Implementation:
This service provides a REST API endpoint for account details inquiry,
replacing the MQ request/response pattern with HTTP request/response.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict, field
from decimal import Decimal
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class AccountRequest:
    """
    Account request message format.
    
    Original COBOL format:
        01 ACCT-REQUEST-MSG.
           05 REQUEST-TYPE        PIC X(4) VALUE 'ACCT'.
           05 REQUEST-ID          PIC X(8).
           05 ACCOUNT-NUMBER      PIC X(11).
    """
    request_type: str = "ACCT"
    request_id: str = ""
    account_number: str = ""


@dataclass
class AccountData:
    """
    Account data structure matching the original CVACT01Y copybook.
    
    Original COBOL layout (simplified):
        05  ACCT-ID                    PIC 9(11).
        05  ACCT-ACTIVE-STATUS         PIC X(01).
        05  ACCT-CURR-BAL              PIC S9(10)V99.
        05  ACCT-CREDIT-LIMIT          PIC S9(10)V99.
        05  ACCT-CASH-CREDIT-LIMIT     PIC S9(10)V99.
        05  ACCT-OPEN-DATE             PIC X(10).
        05  ACCT-EXPIRAION-DATE        PIC X(10).
        05  ACCT-REISSUE-DATE          PIC X(10).
        05  ACCT-CURR-CYC-CREDIT       PIC S9(10)V99.
        05  ACCT-CURR-CYC-DEBIT        PIC S9(10)V99.
        05  ACCT-GROUP-ID              PIC X(10).
    """
    account_id: str = ""
    active_status: str = ""
    current_balance: float = 0.0
    credit_limit: float = 0.0
    cash_credit_limit: float = 0.0
    open_date: str = ""
    expiration_date: str = ""
    reissue_date: str = ""
    current_cycle_credit: float = 0.0
    current_cycle_debit: float = 0.0
    group_id: str = ""


@dataclass
class AccountResponse:
    """
    Account response message format.
    
    Original COBOL format:
        01 ACCT-RESPONSE-MSG.
           05 RESPONSE-TYPE       PIC X(4) VALUE 'ACCT'.
           05 RESPONSE-ID         PIC X(8).
           05 ACCOUNT-DATA        PIC X(300).
    """
    response_type: str = "ACCT"
    response_id: str = ""
    success: bool = False
    error_message: str = ""
    account_data: Optional[AccountData] = None


class AccountService:
    """
    Provides account details inquiry functionality.
    
    This is the modernized equivalent of the COACCT01 COBOL program
    that handled account inquiries via MQ in the original CardDemo
    application.
    
    In a production environment, this would connect to a database
    (replacing the VSAM file access). For demonstration purposes,
    this uses sample data.
    """
    
    SAMPLE_ACCOUNTS: Dict[str, AccountData] = {
        "00000000001": AccountData(
            account_id="00000000001",
            active_status="Y",
            current_balance=5000.00,
            credit_limit=10000.00,
            cash_credit_limit=2000.00,
            open_date="2020-01-15",
            expiration_date="2025-01-15",
            reissue_date="2024-01-15",
            current_cycle_credit=500.00,
            current_cycle_debit=1500.00,
            group_id="PREMIUM"
        ),
        "00000000002": AccountData(
            account_id="00000000002",
            active_status="Y",
            current_balance=2500.50,
            credit_limit=5000.00,
            cash_credit_limit=1000.00,
            open_date="2021-06-20",
            expiration_date="2026-06-20",
            reissue_date="2025-06-20",
            current_cycle_credit=200.00,
            current_cycle_debit=750.00,
            group_id="STANDARD"
        ),
        "00000000003": AccountData(
            account_id="00000000003",
            active_status="N",
            current_balance=0.00,
            credit_limit=3000.00,
            cash_credit_limit=500.00,
            open_date="2019-03-10",
            expiration_date="2024-03-10",
            reissue_date="",
            current_cycle_credit=0.00,
            current_cycle_debit=0.00,
            group_id="BASIC"
        ),
    }
    
    def __init__(self, data_source: Optional[Dict[str, AccountData]] = None):
        """
        Initialize the account service.
        
        Args:
            data_source: Optional dictionary of account data. If not provided,
                        sample data will be used.
        """
        self._accounts = data_source if data_source else self.SAMPLE_ACCOUNTS.copy()
        self._request_counter = 0
    
    def _generate_request_id(self) -> str:
        """Generate a unique request ID (8 characters like original)"""
        self._request_counter += 1
        return f"{self._request_counter:08d}"
    
    def _normalize_account_number(self, account_number: str) -> str:
        """
        Normalize account number to 11-digit format.
        
        The original COBOL used PIC 9(11) for account numbers.
        """
        account_number = account_number.strip()
        if account_number.isdigit():
            return account_number.zfill(11)
        return account_number
    
    def get_account(
        self,
        account_number: str,
        request_id: Optional[str] = None
    ) -> AccountResponse:
        """
        Get account details by account number.
        
        This method mirrors the original COACCT01 functionality where:
        1. A request message with account number was received from the input queue
        2. The account data was read from VSAM file using EXEC CICS READ
        3. A response message was sent to the reply queue
        
        Args:
            account_number: The account number to look up (11 digits)
            request_id: Optional request ID for correlation
            
        Returns:
            AccountResponse with account details or error message
        """
        if not request_id:
            request_id = self._generate_request_id()
        
        normalized_account = self._normalize_account_number(account_number)
        
        logger.info(f"Account inquiry: request_id={request_id}, account={normalized_account}")
        
        if normalized_account in self._accounts:
            account_data = self._accounts[normalized_account]
            response = AccountResponse(
                response_type="ACCT",
                response_id=request_id,
                success=True,
                error_message="",
                account_data=account_data
            )
            logger.info(f"Account found: {normalized_account}")
        else:
            response = AccountResponse(
                response_type="ACCT",
                response_id=request_id,
                success=False,
                error_message=f"Account not found: {normalized_account}",
                account_data=None
            )
            logger.warning(f"Account not found: {normalized_account}")
        
        return response
    
    def process_request(self, request: AccountRequest) -> AccountResponse:
        """
        Process an account request message.
        
        This method simulates the original MQ message processing flow.
        
        Args:
            request: AccountRequest message
            
        Returns:
            AccountResponse message
        """
        if request.request_type != "ACCT":
            logger.warning(f"Invalid request type: {request.request_type}")
            return AccountResponse(
                response_type="ACCT",
                response_id=request.request_id or self._generate_request_id(),
                success=False,
                error_message=f"Invalid request type: {request.request_type}",
                account_data=None
            )
        
        return self.get_account(request.account_number, request.request_id)
    
    def list_accounts(self) -> list:
        """
        List all available account numbers.
        
        This is a convenience method not present in the original COBOL program.
        
        Returns:
            List of account numbers
        """
        return list(self._accounts.keys())


def create_fastapi_app():
    """
    Create a FastAPI application for the account service.
    
    This provides a REST API equivalent to the original MQ interface.
    """
    try:
        from fastapi import FastAPI, HTTPException, Query
        from pydantic import BaseModel
        from typing import List
    except ImportError:
        logger.error("FastAPI not installed. Install with: pip install fastapi uvicorn")
        return None
    
    app = FastAPI(
        title="CardDemo Account Service",
        description="Modernized equivalent of COACCT01 (CDRA transaction)",
        version="1.0.0"
    )
    
    service = AccountService()
    
    class AccountRequestModel(BaseModel):
        request_type: str = "ACCT"
        request_id: str = ""
        account_number: str
    
    class AccountDataModel(BaseModel):
        account_id: str
        active_status: str
        current_balance: float
        credit_limit: float
        cash_credit_limit: float
        open_date: str
        expiration_date: str
        reissue_date: str
        current_cycle_credit: float
        current_cycle_debit: float
        group_id: str
    
    class AccountResponseModel(BaseModel):
        response_type: str
        response_id: str
        success: bool
        error_message: str
        account_data: Optional[AccountDataModel] = None
    
    @app.get("/api/v1/accounts/{account_number}", response_model=AccountResponseModel)
    async def get_account(account_number: str):
        """
        Get account details by account number.
        
        This endpoint is the REST equivalent of the CDRA transaction
        that retrieved account details via MQ.
        """
        response = service.get_account(account_number)
        result = {
            "response_type": response.response_type,
            "response_id": response.response_id,
            "success": response.success,
            "error_message": response.error_message,
            "account_data": asdict(response.account_data) if response.account_data else None
        }
        return result
    
    @app.post("/api/v1/accounts/inquiry", response_model=AccountResponseModel)
    async def post_account_inquiry(request: AccountRequestModel):
        """
        Process an account inquiry request.
        
        This endpoint simulates the original MQ request/response pattern
        where a request message was sent and a response was received.
        """
        req = AccountRequest(
            request_type=request.request_type,
            request_id=request.request_id,
            account_number=request.account_number
        )
        response = service.process_request(req)
        result = {
            "response_type": response.response_type,
            "response_id": response.response_id,
            "success": response.success,
            "error_message": response.error_message,
            "account_data": asdict(response.account_data) if response.account_data else None
        }
        return result
    
    @app.get("/api/v1/accounts", response_model=List[str])
    async def list_accounts():
        """
        List all available account numbers.
        
        This is a convenience endpoint not present in the original COBOL program.
        """
        return service.list_accounts()
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint"""
        return {"status": "healthy", "service": "account-service"}
    
    return app


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Account Service - Modernized COACCT01 equivalent"
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start the REST API server"
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8002,
        help="Port to bind to (default: 8002)"
    )
    parser.add_argument(
        "--account",
        help="Account number to look up"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available accounts"
    )
    
    args = parser.parse_args()
    
    if args.serve:
        try:
            import uvicorn
            app = create_fastapi_app()
            if app:
                uvicorn.run(app, host=args.host, port=args.port)
            else:
                print("Failed to create FastAPI app. Install dependencies with:")
                print("  pip install fastapi uvicorn")
                exit(1)
        except ImportError:
            print("uvicorn not installed. Install with: pip install uvicorn")
            exit(1)
    elif args.list:
        service = AccountService()
        accounts = service.list_accounts()
        print("\nAvailable Accounts")
        print("=" * 40)
        for account in accounts:
            print(f"  {account}")
    elif args.account:
        service = AccountService()
        response = service.get_account(args.account)
        
        print("\nAccount Service Response")
        print("=" * 40)
        print(f"Response Type: {response.response_type}")
        print(f"Response ID: {response.response_id}")
        print(f"Success: {response.success}")
        
        if response.success and response.account_data:
            print(f"\nAccount Details:")
            print(f"  Account ID: {response.account_data.account_id}")
            print(f"  Status: {'Active' if response.account_data.active_status == 'Y' else 'Inactive'}")
            print(f"  Current Balance: ${response.account_data.current_balance:,.2f}")
            print(f"  Credit Limit: ${response.account_data.credit_limit:,.2f}")
            print(f"  Cash Credit Limit: ${response.account_data.cash_credit_limit:,.2f}")
            print(f"  Open Date: {response.account_data.open_date}")
            print(f"  Expiration Date: {response.account_data.expiration_date}")
            print(f"  Reissue Date: {response.account_data.reissue_date}")
            print(f"  Current Cycle Credit: ${response.account_data.current_cycle_credit:,.2f}")
            print(f"  Current Cycle Debit: ${response.account_data.current_cycle_debit:,.2f}")
            print(f"  Group ID: {response.account_data.group_id}")
        else:
            print(f"Error: {response.error_message}")
    else:
        service = AccountService()
        print("\nAccount Service - Sample Data")
        print("=" * 40)
        print("\nAvailable accounts:")
        for account_id in service.list_accounts():
            response = service.get_account(account_id)
            if response.account_data:
                status = "Active" if response.account_data.active_status == "Y" else "Inactive"
                print(f"  {account_id}: {status}, Balance: ${response.account_data.current_balance:,.2f}")
        
        print("\nUsage:")
        print("  python account_service.py --account 00000000001")
        print("  python account_service.py --list")
        print("  python account_service.py --serve")
