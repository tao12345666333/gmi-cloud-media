#!/usr/bin/env python3
"""Submit one GMI media request, poll it, and download every URL in the outcome.

usage: gmi.py MODEL OUT_PREFIX '<json payload>' [--timeout=SECONDS]

Examples:
  gmi.py gpt-image-2.6-sunburst-generate hero '{"prompt":"...","size":"1024x1024"}'
  gmi.py kling-v3-image-to-video shot1 '{"image":"https://...","prompt":"...","duration":"5","mode":"pro"}'

Writes OUT_PREFIX-0.png, OUT_PREFIX-1.png, ... and prints each saved path.
Requires GMI_API_KEY in the environment.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey"
DONE = {"success", "finished", "completed"}
FAILED = {"failed", "error", "cancelled"}


def key():
    k = os.environ.get("GMI_API_KEY")
    if not k:
        sys.exit("GMI_API_KEY is not set (export it, or `set -a; . ./.env; set +a`)")
    return k


def call(method, path, body=None):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"[gmi] {method} {path} -> {e.code}: {e.read()[:800].decode(errors='replace')}")


def urls(node):
    if isinstance(node, str) and node.startswith("http"):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from urls(v)
    elif isinstance(node, list):
        for v in node:
            yield from urls(v)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    timeout = 1800
    for a in sys.argv[1:]:
        if a.startswith("--timeout="):
            timeout = int(a.split("=", 1)[1])
    if len(args) != 3:
        sys.exit(__doc__)
    model, prefix, payload = args[0], args[1], json.loads(args[2])

    rid = call("POST", "/requests", {"model": model, "payload": payload})["request_id"]
    print(f"[{prefix}] {model} request {rid}", flush=True)

    t0 = time.time()
    while True:
        st = call("GET", f"/requests/{rid}")
        status = st.get("status")
        if status in DONE:
            break
        if status in FAILED:
            sys.exit(f"[{prefix}] FAILED: {json.dumps(st)[:1500]}")
        if time.time() - t0 > timeout:
            sys.exit(f"[{prefix}] TIMEOUT after {timeout}s (request {rid})")
        time.sleep(4)

    outcome = st.get("outcome") or {}
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)
    seen, kept = set(), []
    for u in urls(outcome):
        if u in seen:
            continue
        seen.add(u)
        if "thumbnail" in u and len(seen) > 1:
            continue
        kept.append(u)

    for i, u in enumerate(kept):
        ext = os.path.splitext(u.split("?")[0])[1] or ".bin"
        path = f"{prefix}-{i}{ext}"
        urllib.request.urlretrieve(u, path)
        print(f"[{prefix}] saved {path}", flush=True)
    if not kept:
        print(f"[{prefix}] outcome had no urls: {json.dumps(outcome)[:800]}", flush=True)
    print(f"[{prefix}] done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
