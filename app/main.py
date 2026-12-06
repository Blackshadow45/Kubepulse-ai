import asyncio
import os
import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel

app = FastAPI(title="KubePulse AI Inference Worker")

MODEL_NAME = os.getenv("MODEL_NAME", "llama-3-8b-simulated")
IN_FLIGHT = Gauge("kubepulse_inflight_requests", "Active concurrent inference requests")
REQUESTS_TOTAL = Counter("kubepulse_inference_requests_total", "Total inference requests", ["status"])
TOKENS_TOTAL = Counter("kubepulse_tokens_generated_total", "Total simulated tokens generated")
LATENCY_SEC = Histogram("kubepulse_inference_duration_seconds", "Inference request duration in seconds")


class GenerateRequest(BaseModel):
    prompt: str
    max_tokens: int = 64


@app.get("/healthz")
def healthz():
    return {"status": "ok", "model": MODEL_NAME}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "model": MODEL_NAME}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/generate")
async def generate(req: GenerateRequest):
    if not req.prompt.strip():
        REQUESTS_TOTAL.labels(status="400").inc()
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    IN_FLIGHT.inc()
    start = time.perf_counter()
    try:
        tokens = max(1, min(req.max_tokens, 256))
        await asyncio.sleep(min(0.05 * (tokens / 32), 0.5))
        TOKENS_TOTAL.inc(tokens)
        REQUESTS_TOTAL.labels(status="200").inc()
        elapsed = round(time.perf_counter() - start, 4)
        return {
            "model": MODEL_NAME,
            "tokens_generated": tokens,
            "latency_sec": elapsed,
            "response": f"[{MODEL_NAME}] Processed prompt: {req.prompt[:60]}",
        }
    finally:
        LATENCY_SEC.observe(time.perf_counter() - start)
        IN_FLIGHT.dec()
