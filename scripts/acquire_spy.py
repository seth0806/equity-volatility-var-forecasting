"""Acquire one immutable Yahoo SPY daily chart response and record its provenance."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
START = 1262304000  # 2010-01-01 00:00:00 UTC
END = int(datetime.now(timezone.utc).timestamp())
PARAMS = {
    "period1": START,
    "period2": END,
    "interval": "1d",
    "events": "div,splits",
    "includeAdjustedClose": "true",
}
URL = "https://query1.finance.yahoo.com/v8/finance/chart/SPY?" + urlencode(PARAMS)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    request = Request(URL, headers={"User-Agent": "Mozilla/5.0 (academic research)"})
    with urlopen(request, timeout=60) as response:
        body = response.read()
        status = response.status
        headers = dict(response.headers.items())
    retrieved_at = datetime.now(timezone.utc).isoformat()
    digest = hashlib.sha256(body).hexdigest()
    payload = json.loads(body)
    if payload.get("chart", {}).get("error") or not payload.get("chart", {}).get("result"):
        raise ValueError("Yahoo response has no usable chart result")
    path = RAW / f"spy_yahoo_chart_{retrieved_at[:10]}_{digest[:12]}.json"
    path.write_bytes(body)
    manifest = {
        "provider": "Yahoo Finance chart API",
        "url": URL,
        "retrieved_at_utc": retrieved_at,
        "http_status": status,
        "response_headers": headers,
        "raw_file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": digest,
        "bytes": len(body),
    }
    manifest_path = RAW / f"spy_yahoo_chart_{retrieved_at[:10]}_{digest[:12]}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "response_headers"}, indent=2))


if __name__ == "__main__":
    main()
