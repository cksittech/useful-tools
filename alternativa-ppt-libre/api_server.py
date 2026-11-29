from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import common
from data import APP_NAME, GENERATE_ERROR_RESPONSES, SECURITY_HEADERS, GenerateRequest

app = FastAPI(docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://cksittech.github.io", "null"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response


@app.exception_handler(RequestValidationError)
def request_validation_error_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"detail": common.validation_message(exc.errors())})


@app.exception_handler(ValueError)
def value_error_handler(_request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(common.GenerationError)
def generation_error_handler(_request: Request, exc: common.GenerationError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.post("/api/generate", responses=GENERATE_ERROR_RESPONSES)
def generate(req: GenerateRequest):
    return {"markdown": common.generate_markdown(req.request, req.current)}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/who")
def who():
    return {"name": APP_NAME, "path": str(Path(__file__).parent.resolve())}
