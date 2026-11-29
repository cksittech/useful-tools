from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import common
from data import ANSIBLE_POST_RESPONSES, APP_NAME, PDF_ERROR_RESPONSES, AnsibleRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    common.start_snapshot_export()
    yield


app = FastAPI(lifespan=lifespan)

# Only the GitHub Pages copy and index.html opened as file:// (Origin "null") may call this;
# any other site open in the browser could otherwise drive this PC.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://cksittech.github.io", "null"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.update(common.security_headers(request.url.path, (app.docs_url, app.redoc_url)))
    if response.status_code == 405:
        response.headers["Allow"] = common.allowed_methods(app.routes, request.url.path)
    return response


@app.get("/api/pdfs")
def pdfs():
    return {"pdfs": common.list_pdfs()}


@app.get("/api/items", responses=PDF_ERROR_RESPONSES)
def items(pdf: str):
    try:
        return {"items": common.list_items(pdf)}
    except FileNotFoundError:
        raise HTTPException(404, f"PDF not found: {pdf}")
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@app.get("/api/recommendation", responses=PDF_ERROR_RESPONSES)
def recommendation(pdf: str, number: str):
    try:
        return common.get_recommendation(pdf, number)
    except FileNotFoundError:
        raise HTTPException(404, f"PDF not found: {pdf}")
    except KeyError:
        raise HTTPException(404, f"Recommendation not found: {number}")
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@app.get("/api/ansible")
def ansible_status(pdf: str, number: str):
    return common.get_ansible(pdf, number)


@app.post("/api/ansible", responses=ANSIBLE_POST_RESPONSES)
def ansible_start(req: AnsibleRequest):
    try:
        return common.start_ansible(req.pdf, req.number)
    except FileNotFoundError:
        raise HTTPException(404, f"PDF not found: {req.pdf}")
    except KeyError:
        raise HTTPException(404, f"Recommendation not found: {req.number}")
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/who")
def who():
    return {"name": APP_NAME, "path": str(Path(__file__).parent.resolve())}
