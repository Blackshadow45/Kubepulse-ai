<div align="center">

# ⚡ KubePulse AI

### Cloud-Native GPU Inference & FinOps Observability Platform

*Serve smarter. Scale automatically. Know exactly what every request costs.*

<br/>

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=prometheus&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo%20CD-EF7B4D?style=for-the-badge&logo=argo&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Trivy](https://img.shields.io/badge/Trivy-1904DA?style=for-the-badge&logo=aqua&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)

<br/>

![Burst](https://img.shields.io/badge/Burst%20Test-400%2F400%20passed-success?style=flat-square)
![Speed](https://img.shields.io/badge/Throughput-99.2%20req%2Fs-blue?style=flat-square)
![5xx](https://img.shields.io/badge/5xx%20Errors-0-brightgreen?style=flat-square)
![Security](https://img.shields.io/badge/Container-non--root-informational?style=flat-square)

<br/>

<img src="assets/playground-ui-full.png" alt="KubePulse AI Playground — Full Slice" width="90%"/>

</div>

---

## 📖 Table of Contents

- [✨ Highlights](#-highlights)
- [🏗️ Architecture](#️-architecture)
- [🎛️ GPU Time-Slicing & FinOps Profiles](#️-gpu-time-slicing--finops-profiles)
- [📊 Benchmark & Test Results](#-benchmark--test-results)
- [📡 Observability](#-observability)
- [🔄 GitOps & CI/CD](#-gitops--cicd)
- [📁 Repository Structure](#-repository-structure)
- [🚀 Quick Start](#-quick-start)

---

## ✨ Highlights

| | Feature | Details |
|---|---|---|
| 🧠 | **Inference API** | FastAPI worker with `POST /generate`, `GET /metrics`, `GET /healthz` |
| 🎛️ | **GPU Time-Slicing** | `quarter` / `half` / `full` slice profiles with different latency & cost trade-offs |
| 💰 | **FinOps Cost Engine** | Per-request cost tracking in **USD & INR** |
| 📈 | **Autoscaling** | HPA scales 1–4 replicas at 50% CPU |
| 🔭 | **Observability** | Custom Prometheus counters, gauges & latency histograms + `PrometheusRule` alerts |
| 🛡️ | **Input Validation** | Empty prompts → `HTTP 400`, invalid GPU slices → `HTTP 422` |
| 🔐 | **Secure by Default** | Multi-stage, non-root Docker image (`uid=1000`) + Trivy scans in CI |
| 🔁 | **GitOps** | Argo CD with `automated`, `prune: true`, `selfHeal: true` |
| 🎮 | **Playground UI** | Interactive web UI served at `GET /` |

---

## 🏗️ Architecture

```mermaid
flowchart TD
    A["🖥️ Client / Playground UI<br/>GET /"] --> B["☸️ Kubernetes Service<br/>kubepulse-inference:8000"]
    H["📈 HPA<br/>CPU 50% · 1–4 replicas"] -. scales .-> B
    B --> C["⚡ FastAPI Inference Worker<br/>v4 · non-root · Python 3.12-slim"]
    C --> D["POST /generate<br/>GPU Time-Slicing + USD/INR Cost Engine"]
    C --> E["GET /metrics<br/>Prometheus counters, gauges, histograms"]
    C --> F["GET /healthz<br/>Liveness & Readiness probes"]
    E --> G["🔭 Prometheus + PrometheusRule alerts"]
```

<details>
<summary><b>📝 Plain-text version</b></summary>

```text
Client / Playground UI (GET /)
        |
        v
Kubernetes Service (kubepulse-inference:8000) --> HPA (CPU 50%, 1-4 Replicas)
        |
        v
FastAPI Inference Worker (v4, non-root Python 3.12-slim)
  |-- POST /generate  --> GPU Time-Slicing (quarter / half / full) + USD/INR Cost Engine
  |-- GET  /metrics   --> Prometheus Counters, Gauges & Latency Histograms
  +-- GET  /healthz   --> Liveness & Readiness Probes
```

</details>

---

## 🎛️ GPU Time-Slicing & FinOps Profiles

Choose the right balance between **speed** and **spend** for every request.

| Slice Profile | 💾 Allocated VRAM | ⏱️ Latency (`128` tokens) | 💵 Est. Cost (USD / INR) | ⚖️ Trade-off |
| :--- | :---: | :---: | :---: | :--- |
| 🟢 `quarter` | 20 GB | `~0.251s` | `$0.000044` / `₹0.0037` | Lowest cost, higher latency |
| 🟡 `half` | 40 GB | `~0.171s` | `$0.000059` / `₹0.0050` | Balanced latency & cost |
| 🔴 `full` | 80 GB | `~0.101s` | `$0.000070` / `₹0.0059` | Fastest response, higher cost |

<div align="center">
<img src="assets/playground-ui-quarter.png" alt="KubePulse AI Playground — Quarter Slice" width="90%"/>
<br/>
<sub>Playground UI running on the <code>quarter</code> slice</sub>
</div>

> 💡 **Rule of thumb:** use `quarter` for cost-sensitive batch work, `full` for latency-critical traffic, and `half` when you want both.

---

## 📊 Benchmark & Test Results

| 🧪 Test | ✅ Result |
| :--- | :--- |
| **Burst Load Test (200 requests)** | `200/200` succeeded in `4.02s` → `49.8 req/s` |
| **Burst Load Test (400 requests)** | `400/400` succeeded in `4.03s` → `99.2 req/s` |
| **Server Errors** | Zero `5xx` errors |
| **Empty Prompt** | Returns `HTTP 400` — `Prompt cannot be empty` |
| **Invalid GPU Slice** | Returns `HTTP 422` |
| **Container Security** | Non-root execution verified (`uid=1000(appuser)`) inside runtime pods |
| **Vulnerability Scanning** | Trivy scan runs in GitHub Actions CI |

---

## 📡 Observability

### Custom Prometheus Metrics

| Metric | Purpose |
| :--- | :--- |
| `kubepulse_inference_requests_total` | Total inference requests served |
| `kubepulse_tokens_generated_total` | Total tokens generated |
| `kubepulse_inference_cost_usd_total` | Cumulative inference cost in USD |

### 🚨 Alerts (`PrometheusRule`)

- **Latency alert** — fires on high `p95` inference latency
- **GPU spend alert** — fires when the hourly GPU spend rate crosses the threshold

---

## 🔄 GitOps & CI/CD

```text
 git push ──► GitHub Actions ──► Docker build ──► Trivy scan
     │
     └──────► Argo CD ──► automated sync (prune + selfHeal) ──► Kubernetes cluster
```

- **GitHub Actions** — automated Docker build and Trivy container vulnerability scanning
- **Argo CD** — declarative `Application` manifest with `automated` sync, `prune: true` and `selfHeal: true`, so the cluster always matches Git

---

## 📁 Repository Structure

```text
kubepulse-ai/
├── 📂 app/                  # FastAPI engine, Prometheus instrumentation,
│                            # embedded Playground UI, multi-stage non-root Dockerfile
├── 📂 k8s/
│   ├── base/                # Core Deployment & Service manifests
│   ├── autoscaling/         # HorizontalPodAutoscaler (hpa.yaml)
│   └── gpu/                 # GPU slice deployment profile (gpu-slice-deployment.yaml)
├── 📂 monitoring/           # PrometheusRule: p95 latency + hourly GPU spend alerts
├── 📂 gitops/               # Argo CD Application manifest
├── 📂 loadtest/             # Concurrent burst traffic generator (burst_test.py)
└── 📂 .github/workflows/    # Docker build + Trivy vulnerability scanning
```

---

## 🚀 Quick Start

### Prerequisites

`Docker` · `kind` · `kubectl` · `Python 3`

### 1️⃣ Build, load & deploy on `kind`

```bash
docker build -t kubepulse-inference:v4 -f app/Dockerfile app
kind load docker-image kubepulse-inference:v4 --name kubepulse-lab
kubectl apply -f k8s/base/
kubectl port-forward --address 0.0.0.0 svc/kubepulse-inference 8080:8000
```

### 2️⃣ Open the Playground

👉 **http://127.0.0.1:8080/**

### 3️⃣ Fire a burst load test 🔥

```bash
python3 loadtest/burst_test.py --requests 400 --workers 30 --slice full --tokens 256
```

| Flag | Meaning |
| :--- | :--- |
| `--requests` | Total number of requests to send |
| `--workers` | Number of concurrent workers |
| `--slice` | GPU slice profile: `quarter`, `half` or `full` |
| `--tokens` | Tokens to generate per request |

---

<div align="center">

### ⭐ If you like KubePulse AI, give it a star!

Built with ❤️ using FastAPI · Kubernetes · Prometheus · Argo CD

</div>
