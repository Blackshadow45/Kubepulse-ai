import argparse
import concurrent.futures
import json
import subprocess
import time


def send_one(url: str, idx: int, gpu_slice: str, max_tokens: int) -> bool:
    payload = json.dumps({
        "prompt": f"Burst inference request #{idx}",
        "max_tokens": max_tokens,
        "gpu_slice": gpu_slice,
    })
    cmd = [
        "curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
        "-X", "POST", url,
        "-H", "Content-Type: application/json",
        "-d", payload,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return res.stdout.strip() == "200"
    except subprocess.SubprocessError:
        return False


def main():
    parser = argparse.ArgumentParser(description="KubePulse AI burst load tester")
    parser.add_argument("--url", default="http://localhost:8080/generate")
    parser.add_argument("--requests", type=int, default=400)
    parser.add_argument("--workers", type=int, default=30)
    parser.add_argument("--slice", default="full", choices=["quarter", "half", "full"])
    parser.add_argument("--tokens", type=int, default=256)
    args = parser.parse_args()

    start = time.perf_counter()
    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(send_one, args.url, i, args.slice, args.tokens)
            for i in range(args.requests)
        ]
        for fut in concurrent.futures.as_completed(futures):
            if fut.result():
                ok += 1

    elapsed = time.perf_counter() - start
    print(f"Completed: {ok}/{args.requests} ok in {elapsed:.2f}s ({args.requests/max(elapsed,0.01):.1f} req/s)")


if __name__ == "__main__":
    main()
