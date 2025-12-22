"""
Date Service - Modernized equivalent of CODATE01.cbl (CDRD transaction)

Original Mainframe Functionality:
- CODATE01.cbl: CICS program that handles system date inquiry via MQ
- Transaction CDRD: Inquire System Date via MQ request/response pattern

The original program:
1. Retrieves queue name from CICS
2. Opens input queue for GET processing
3. Opens output queue for PUT processing
4. Gets request message from input queue
5. Processes request and sends system date to reply queue

Modernized Implementation:
This service provides a REST API endpoint for system date inquiry,
replacing the MQ request/response pattern with HTTP request/response.
"""

import logging
from datetime import datetime, timezone
from typing import Optional
from dataclasses import dataclass, asdict
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class DateRequest:
    """
    Date request message format.
    
    Original COBOL format:
        01 DATE-REQUEST-MSG.
           05 REQUEST-TYPE        PIC X(4) VALUE 'DATE'.
           05 REQUEST-ID          PIC X(8).
    """
    request_type: str = "DATE"
    request_id: str = ""


@dataclass
class DateResponse:
    """
    Date response message format.
    
    Original COBOL format:
        01 DATE-RESPONSE-MSG.
           05 RESPONSE-TYPE       PIC X(4) VALUE 'DATE'.
           05 RESPONSE-ID         PIC X(8).
           05 SYSTEM-DATE         PIC X(10).
    """
    response_type: str = "DATE"
    response_id: str = ""
    system_date: str = ""
    system_time: str = ""
    timestamp_utc: str = ""
    timestamp_local: str = ""


class DateService:
    """
    Provides system date inquiry functionality.
    
    This is the modernized equivalent of the CODATE01 COBOL program
    that handled system date inquiries via MQ in the original CardDemo
    application.
    """
    
    def __init__(self):
        """Initialize the date service."""
        self._request_counter = 0
    
    def _generate_request_id(self) -> str:
        """Generate a unique request ID (8 characters like original)"""
        self._request_counter += 1
        return f"{self._request_counter:08d}"
    
    def get_system_date(self, request_id: Optional[str] = None) -> DateResponse:
        """
        Get the current system date.
        
        This method mirrors the original CODATE01 functionality where:
        1. A request message was received from the input queue
        2. The system date was retrieved using CICS ASKTIME/FORMATTIME
        3. A response message was sent to the reply queue
        
        Args:
            request_id: Optional request ID for correlation. If not provided,
                       a new ID will be generated.
                       
        Returns:
            DateResponse with system date information
        """
        if not request_id:
            request_id = self._generate_request_id()
        
        now_utc = datetime.now(timezone.utc)
        now_local = datetime.now()
        
        response = DateResponse(
            response_type="DATE",
            response_id=request_id,
            system_date=now_local.strftime("%Y-%m-%d"),
            system_time=now_local.strftime("%H:%M:%S"),
            timestamp_utc=now_utc.isoformat(),
            timestamp_local=now_local.isoformat()
        )
        
        logger.info(f"Date inquiry processed: request_id={request_id}, date={response.system_date}")
        
        return response
    
    def process_request(self, request: DateRequest) -> DateResponse:
        """
        Process a date request message.
        
        This method simulates the original MQ message processing flow.
        
        Args:
            request: DateRequest message
            
        Returns:
            DateResponse message
        """
        if request.request_type != "DATE":
            logger.warning(f"Invalid request type: {request.request_type}")
        
        return self.get_system_date(request.request_id)


def create_fastapi_app():
    """
    Create a FastAPI application for the date service.
    
    This provides a REST API equivalent to the original MQ interface.
    """
    try:
        from fastapi import FastAPI, HTTPException
        from pydantic import BaseModel
    except ImportError:
        logger.error("FastAPI not installed. Install with: pip install fastapi uvicorn")
        return None
    
    app = FastAPI(
        title="CardDemo Date Service",
        description="Modernized equivalent of CODATE01 (CDRD transaction)",
        version="1.0.0"
    )
    
    service = DateService()
    
    class DateRequestModel(BaseModel):
        request_type: str = "DATE"
        request_id: str = ""
    
    class DateResponseModel(BaseModel):
        response_type: str
        response_id: str
        system_date: str
        system_time: str
        timestamp_utc: str
        timestamp_local: str
    
    @app.get("/api/v1/date", response_model=DateResponseModel)
    async def get_date():
        """
        Get the current system date.
        
        This endpoint is the REST equivalent of the CDRD transaction
        that retrieved system date via MQ.
        """
        response = service.get_system_date()
        return asdict(response)
    
    @app.post("/api/v1/date", response_model=DateResponseModel)
    async def post_date(request: DateRequestModel):
        """
        Process a date request.
        
        This endpoint simulates the original MQ request/response pattern
        where a request message was sent and a response was received.
        """
        req = DateRequest(
            request_type=request.request_type,
            request_id=request.request_id
        )
        response = service.process_request(req)
        return asdict(response)
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint"""
        return {"status": "healthy", "service": "date-service"}
    
    return app


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Date Service - Modernized CODATE01 equivalent"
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
        default=8001,
        help="Port to bind to (default: 8001)"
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
    else:
        service = DateService()
        response = service.get_system_date()
        
        print("\nDate Service Response")
        print("=" * 40)
        print(f"Response Type: {response.response_type}")
        print(f"Response ID: {response.response_id}")
        print(f"System Date: {response.system_date}")
        print(f"System Time: {response.system_time}")
        print(f"UTC Timestamp: {response.timestamp_utc}")
        print(f"Local Timestamp: {response.timestamp_local}")
        
        print("\nJSON Output:")
        print(json.dumps(asdict(response), indent=2))
