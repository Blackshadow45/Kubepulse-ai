import asyncio
import os
import time
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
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


PLAYGROUND_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>KubePulse AI — GPU Inference & FinOps Playground</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body { margin: 0; background: #0f172a; color: #e2e8f0; padding: 24px; }
    .container { max-width: 920px; margin: 0 auto; }
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
    .badge { background: #1e293b; border: 1px solid #334155; padding: 6px 12px; border-radius: 999px; font-size: 13px; color: #38bdf8; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 20px; margin-bottom: 18px; }
    label { display: block; font-size: 13px; color: #94a3b8; margin-bottom: 6px; }
    textarea, select, input { width: 100%; background: #0f172a; color: #f8fafc; border: 1px solid #475569; border-radius: 8px; padding: 10px; font-size: 14px; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 12px; }
    button { background: #0284c7; color: #fff; border: none; border-radius: 8px; padding: 11px 18px; font-size: 14px; font-weight: 600; cursor: pointer; margin-top: 14px; }
    button:hover { background: #0369a1; }
    .btn-secondary { background: #334155; margin-left: 8px; }
    .btn-secondary:hover { background: #475569; }
    .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 14px; }
    .stat { background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 12px; }
    .stat-label { font-size: 12px; color: #94a3b8; }
    .stat-val { font-size: 18px; font-weight: 700; color: #38bdf8; margin-top: 4px; }
    pre { background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 14px; overflow-x: auto; font-size: 13px; white-space: pre-wrap; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div>
        <h2 style="margin:0;">KubePulse AI Playground</h2>
        <div style="font-size:13px;color:#94a3b8;margin-top:4px;">GPU Time-Slicing & FinOps Cost Simulator</div>
      </div>
      <span class="badge" id="modelBadge">Model: loading...</span>
    </div>

    <div class="card">
      <label for="prompt">Inference Prompt</label>
      <textarea id="prompt" rows="3">Compare quarter vs full GPU slicing for LLM serving cost and latency</textarea>

      <div class="row">
        <div>
          <label for="slice">GPU Slice Profile</label>
          <select id="slice">
            <option value="quarter">quarter (20GB VRAM — lower cost, higher latency)</option>
            <option value="half">half (40GB VRAM — balanced)</option>
            <option value="full">full (80GB VRAM — faster latency, higher cost)</option>
          </select>
        </div>
        <div>
          <label for="tokens">Max Tokens (1–256)</label>
          <input id="tokens" type="number" min="1" max="256" value="128" />
        </div>
      </div>

      <button onclick="runInference()">Run Inference</button>
      <button class="btn-secondary" onclick="refreshMetrics()">Refresh Metrics</button>

      <div class="stats">
        <div class="stat"><div class="stat-label">VRAM Allocated</div><div class="stat-val" id="vramVal">-</div></div>
        <div class="stat"><div class="stat-label">Latency</div><div class="stat-val" id="latVal">-</div></div>
        <div class="stat"><div class="stat-label">Cost (USD)</div><div class="stat-val" id="usdVal">-</div></div>
        <div class="stat"><div class="stat-label">Cost (INR)</div><div class="stat-val" id="inrVal">-</div></div>
      </div>

      <label style="margin-top:16px;">Model Response</label>
      <pre id="responseBox">Click "Run Inference" to test a prompt.</pre>
    </div>

    <div class="card">
      <label>Live Prometheus KubePulse Metrics (/metrics)</label>
      <pre id="metricsBox">Loading metrics...</pre>
    </div>
  </div>

  <script>
    const sep = String.fromCharCode(10);

    async function refreshMetrics() {
      const res = await fetch('/metrics');
      const txt = await res.text();
      const lines = txt.split(sep).map(s => s.trim()).filter(l => l.indexOf('kubepulse_') === 0 && l.indexOf('#') !== 0);
      document.getElementById('metricsBox').textContent = lines.join(sep) || 'No kubepulse metrics yet.';
    }

    async function runInference() {
      const prompt = document.getElementById('prompt').value;
      const gpu_slice = document.getElementById('slice').value;
      const max_tokens = parseInt(document.getElementById('tokens').value || '128', 10);
      document.getElementById('responseBox').textContent = 'Running inference...';

      const res = await fetch('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, gpu_slice, max_tokens })
      });
      const data = await res.json();
      if (!res.ok) {
        document.getElementById('responseBox').textContent = JSON.stringify(data, null, 2);
        return;
      }
      document.getElementById('modelBadge').textContent = 'Model: ' + data.model;
      document.getElementById('vramVal').textContent = data.allocated_vram_gb + ' GB';
      document.getElementById('latVal').textContent = data.latency_sec + ' s';
      document.getElementById('usdVal').textContent = '$' + Number(data.estimated_cost_usd).toFixed(6);
      document.getElementById('inrVal').textContent = '₹' + Number(data.estimated_cost_inr).toFixed(4);
      document.getElementById('responseBox').textContent = data.response;
      refreshMetrics();
    }

    fetch('/healthz').then(r => r.json()).then(d => {
      document.getElementById('modelBadge').textContent = 'Model: ' + d.model;
    });
    refreshMetrics();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def playground():
    return PLAYGROUND_HTML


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
