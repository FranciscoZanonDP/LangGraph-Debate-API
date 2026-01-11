"""
Middleware de seguridad para la API REST.
Implementa headers de seguridad OWASP.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware que agrega headers de seguridad OWASP.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Verificar Content-Type para POST/PUT/PATCH (OWASP: validación estricta)
        if request.method in ("POST", "PUT", "PATCH"):
            content_type = request.headers.get("content-type", "")
            # Aceptar "application/json" con o sin charset
            if not (content_type.startswith("application/json") or 
                    content_type.split(";")[0].strip() == "application/json"):
                from fastapi.responses import JSONResponse
                from fastapi import status
                return JSONResponse(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    content={
                        "error": "Content-Type must be application/json",
                        "status_code": 415
                    }
                )
        
        # Procesar request
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Agregar headers de seguridad OWASP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Content-Security-Policy"] = "default-src 'none'"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Agregar tiempo de procesamiento
        response.headers["X-Process-Time"] = str(process_time)
        
        return response