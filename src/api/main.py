"""
Aplicación principal FastAPI para la API REST.
Implementa seguridad OWASP, validación estricta y manejo de errores seguro.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .middleware import SecurityHeadersMiddleware
from .routes import router
from .errors import global_exception_handler
from ..utils.logger import setup_logging, get_logger
from ..debate.config_loader import load_config

# Configurar logging
config = load_config()
logging_config = config.get("logging", {})
setup_logging(
    level=logging_config.get("level", "INFO"),
    format_string=logging_config.get("format"),
    log_file=logging_config.get("file")
)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan events de la aplicación.
    """
    # Startup
    logger.info("Starting API server...")
    yield
    # Shutdown
    logger.info("Shutting down API server...")


# Crear aplicación FastAPI
app = FastAPI(
    title="Debate API",
    description="API REST para el sistema de debate con agentes IA",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Agregar middleware de seguridad (debe ir primero)
app.add_middleware(SecurityHeadersMiddleware)

# Configurar CORS (ajustar según necesidades)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar orígenes permitidos
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=["X-Process-Time"]
)

# Registrar router
app.include_router(router, prefix="/api/v1", tags=["debates"])


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Manejo de errores de validación de Pydantic.
    Retorna solo información necesaria sin exponer detalles internos.
    """
    errors = exc.errors()
    error_messages = []
    
    for error in errors:
        field = ".".join(str(loc) for loc in error.get("loc", []))
        message = error.get("msg", "Validation error")
        error_messages.append(f"{field}: {message}")
    
    logger.warning(f"Validation error: {error_messages}")
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Validation error",
            "details": error_messages,
            "status_code": 400
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Manejo global de excepciones no manejadas.
    Retorna mensajes genéricos en producción.
    """
    logger.exception(f"Unhandled exception: {exc}")
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "An error occurred",
            "status_code": 500
        }
    )


@app.get("/", status_code=status.HTTP_200_OK)
async def root():
    """
    Endpoint raíz.
    """
    return {
        "message": "Debate API",
        "version": "1.0.0",
        "docs": "/docs"
    }