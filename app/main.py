import asyncio
import os
import time
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel

app = FastAPI(title="KubePulse AI Inference & FinOps Worker")

MODEL_NAME = os.getenv("MODEL_NAME", "llama-3-8b-simulated")
GPU_HOURLY_RATE_USD = float(os.getenv("GPU_HOURLY_RATE_USD", "2.50"))
USD_TO_INR = float(os.getenv("USD_TO_INR", "84.0"))

SLICE_PROFILES = {
    "quarter": {"fraction": 0.25, "vram_gb": 20, "speed_factor": 1.25},
    "half": {"fraction": 0.50, "vram_gb": 40, "speed_factor": 0.85},
    "full": {"fraction": 1.00, "vram_gb": 80, "speed_factor": 0.50},
}

IN_FLIGHT = Gauge("kubepulse_inflight_requests", "Active concurrent inference requests")
REQUESTS_TOTAL = Counter("kubepulse_inference_requests_total", "Total inference requests", ["status", "gpu_slice"])
TOKENS_TOTAL = Counter("kubepulse_tokens_generated_total", "Total simulated tokens generated")
COST_USD_TOTAL = Counter("kubepulse_inference_cost_usd_total", "Estimated cumulative GPU inference cost in USD")
LATENCY_SEC = Histogram("kubepulse_inference_duration_seconds", "Inference request duration in seconds")


class GenerateRequest(BaseModel):
    prompt: str
    max_tokens: int = 64
    gpu_slice: Literal["quarter", "half", "full"] = "quarter"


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
        REQUESTS_TOTAL.labels(status="400", gpu_slice=req.gpu_slice).inc()
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    profile = SLICE_PROFILES[req.gpu_slice]
    IN_FLIGHT.inc()
    start = time.perf_counter()
    try:
        tokens = max(1, min(req.max_tokens, 256))
        sim_delay = min(0.05 * (tokens / 32) * profile["speed_factor"], 0.6)
        await asyncio.sleep(sim_delay)

        elapsed = time.perf_counter() - start
        allocated_hourly_usd = GPU_HOURLY_RATE_USD * profile["fraction"]
        request_cost_usd = (allocated_hourly_usd / 3600.0) * elapsed
        request_cost_inr = request_cost_usd * USD_TO_INR

        TOKENS_TOTAL.inc(tokens)
        COST_USD_TOTAL.inc(request_cost_usd)
        REQUESTS_TOTAL.labels(status="200", gpu_slice=req.gpu_slice).inc()

        return {
            "model": MODEL_NAME,
            "gpu_slice": req.gpu_slice,
            "allocated_vram_gb": profile["vram_gb"],
            "tokens_generated": tokens,
            "latency_sec": round(elapsed, 4),
            "estimated_cost_usd": round(request_cost_usd, 8),
            "estimated_cost_inr": round(request_cost_inr, 6),
            "response": f"[{MODEL_NAME} | slice={req.gpu_slice}] Processed prompt: {req.prompt[:60]}",
        }
    finally:
        LATENCY_SEC.observe(time.perf_counter() - start)
        IN_FLIGHT.dec()
