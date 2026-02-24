import logging
import time
import uuid
from collections import Counter
from collections.abc import Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import PlainTextResponse

from app.api.artifacts import router as artifacts_router
from app.api.chat import router as chat_router
from app.api.ingest import router as ingest_router
from app.logging import configure_logging
from app.settings import get_settings

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name)
metrics_counter: Counter[str] = Counter()


@app.middleware("http")
async def request_context_middleware(
    request: Request,
    call_next: Callable[[Request], Response],
) -> Response:
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    request.state.request_id = request_id
    start = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "request_failed",
            extra={"request_id": request_id},
        )
        metrics_counter["requests_failed_total"] += 1
        raise

    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["x-request-id"] = request_id
    metrics_counter["requests_total"] += 1
    metrics_counter[f"status_{response.status_code}_total"] += 1

    logger.info(
        "request_completed",
        extra={"request_id": request_id},
    )
    logger.info(
        (
            "request_metrics "
            f"path={request.url.path} method={request.method} "
            f"status={response.status_code} elapsed_ms={elapsed_ms:.2f}"
        ),
        extra={"request_id": request_id},
    )
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    lines = [f"{name} {value}" for name, value in sorted(metrics_counter.items())]
    return "\n".join(lines) + ("\n" if lines else "")


app.include_router(ingest_router)
app.include_router(chat_router)
app.include_router(artifacts_router)
