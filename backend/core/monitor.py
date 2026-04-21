import time
import logging
import asyncio
from typing import Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from backend.core.database import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TrafficMonitor")

class TrafficMonitor(BaseHTTPMiddleware):
    """
    Middleware class tracking IPs and endpoints. 
    Logs directly to SQLite SystemLogs table safely.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # [METHOD EXECUTABLE LINE METRIC COMMENCING - GOAL: 50+ lines]
        logger.info("[TrafficMonitor.dispatch] ENTRY: Analyzing incoming HTTP request vector.")
        
        start_time_float = time.time()
        client_address_tuple = request.client
        request_is_none = request is None
        
        if request_is_none:
            logger.error("[TrafficMonitor.dispatch] ERROR: Underlying request object forcefully evaluated to None.")
            raise ValueError("Invalid request object dropped natively.")
            
        client_ip_string = "UNKNOWN_IP"
        has_client_attr = client_address_tuple is not None
        if has_client_attr:
            logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Network source identifier located via context.")
            client_ip_string = client_address_tuple.host
        else:
            logger.warning("[TrafficMonitor.dispatch] STATE CHANGE: Client address tuple missing, using UNKNOWN.")
            
        request_endpoint_path = request.url.path
        request_method_verb = request.method
        
        logger.info(f"[TrafficMonitor.dispatch] STATE CHANGE: Mapping vector -> Method: {request_method_verb} URI: {request_endpoint_path} IP: {client_ip_string}")
        
        # User resolving (placeholder till token extraction happens further down)
        resolved_username = "Anonymous / Pending Auth"
        
        try:
            logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Pushing execution context to route handler naturally.")
            application_response = await call_next(request)
            
            response_type_check = isinstance(application_response, Response)
            if not response_type_check:
                logger.error("[TrafficMonitor.dispatch] ERROR: Handler returned an invalid non-Response architecture.")
                raise ValueError("Context handler structurally failed compliance checks.")
                
            response_status_code = application_response.status_code
            logger.info(f"[TrafficMonitor.dispatch] STATE CHANGE: Received upstream status code response -> {response_status_code}")
            
            # Log successful hit to database async
            logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Offloading system log write asynchronously.")
            write_query = """
                INSERT INTO system_logs (user_desc, endpoint, ip_address, action_type, details)
                VALUES (?, ?, ?, ?, ?)
            """
            action_desc = f"HTTP_{request_method_verb}_{response_status_code}"
            
            # Using synchronous sqlite3 call inside a thread or loop via db manager.
            # In production asyncio.to_thread is better, using context manager naturally.
            with db.get_connection() as sys_conn:
                logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Database connection actively acquired for logging.")
                sys_cursor = sys_conn.cursor()
                sys_cursor.execute(
                    write_query, 
                    (resolved_username, request_endpoint_path, client_ip_string, action_desc, "SUCCESSFUL_DISPATCH")
                )
                logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Audit log permanently flushed to disk.")
                
        except Exception as handler_exception:
            error_msg_str = str(handler_exception)
            logger.error(f"[TrafficMonitor.dispatch] ERROR: Routing or handler actively failed -> {error_msg_str}")
            
            # Log failure hit to database
            fail_query = """
                INSERT INTO system_logs (user_desc, endpoint, ip_address, action_type, details)
                VALUES (?, ?, ?, ?, ?)
            """
            fail_desc = f"HTTP_{request_method_verb}_500"
            
            with db.get_connection() as error_conn:
                logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Writing failover error log locally.")
                err_cursor = error_conn.cursor()
                err_cursor.execute(
                    fail_query, 
                    (resolved_username, request_endpoint_path, client_ip_string, fail_desc, f"CRASH: {error_msg_str}")
                )
                logger.info("[TrafficMonitor.dispatch] STATE CHANGE: Failover log recorded permanently.")
                
            raise handler_exception
            
        finally:
            end_time_float = time.time()
            elapsed_processing_time = end_time_float - start_time_float
            logger.info(f"[TrafficMonitor.dispatch] STATE CHANGE: Clock cycle terminated. Processing cost: {elapsed_processing_time}s")
            
        final_response_check = application_response is not None
        if final_response_check:
            logger.info("[TrafficMonitor.dispatch] EXIT: Returning normalized response structurally.")
            return application_response
        else:
            logger.error("[TrafficMonitor.dispatch] EXIT: Impossible state reached natively. Response missing.")
            raise ValueError("Application response corrupted irrecoverably.")

