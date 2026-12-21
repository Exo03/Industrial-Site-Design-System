from fastapi import FastAPI
from server.api.v1.endpoints import users, elements, projects, auth, element_types
from server.db.session import engine
from server.db.base import Base
from server.api.middleware import RequestLoggingMiddleware
import logging
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
app = FastAPI(
    title="Industrial Site Design System API",
    description="API для управления проектами и элементами",
    version="1.0.0",
    docs_url="/api/docs",        
    redoc_url="/api/redoc",      
    openapi_url="/api/openapi.json"
)

app.add_middleware(RequestLoggingMiddleware)

app.include_router(auth.router, prefix="/api/v1", tags=["auth"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(elements.router, prefix="/api/v1", tags=["elements"])
app.include_router(projects.router, prefix="/api/v1", tags=["projects"])
app.include_router(element_types.router, prefix="/api/v1", tags=["element_types"])




log = logging.getLogger("request-logger")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    body = (await request.body()).decode("utf-8", "replace")
    errors = [{"loc": e.get("loc"), "msg": e.get("msg"), "type": e.get("type")}
              for e in exc.errors()]
    log.error("422 %s %s | errors=%s | body=%s",
              request.method, request.url.path, errors, body)
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health", tags=["health"])
async def health_check():
    """Health-check: клиент проверяет доступность сервера перед входом."""
    return {"status": "ok"}
