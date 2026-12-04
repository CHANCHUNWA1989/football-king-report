"""Fetch a single allowlisted OpenLigaDB match snapshot; research only."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from ops.v8_8_openligadb_snapshot import normalize

MAX_BYTES = 2 * 1024 * 1024

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

def _safe_open(request, timeout):
    return build_opener(_NoRedirect()).open(request, timeout=timeout)

def fetch_match(match_id, opener=None, collected=None):
    if type(match_id) is not int or match_id <= 0 or match_id > 2_147_483_647:
        raise ValueError("INVALID_MATCH_ID")
    url = "https://api.openligadb.de/getmatchdata/" + str(match_id)
    request = Request(url, headers={"User-Agent": "football-king-research-evidence/1.0",
                                    "Accept": "application/json"})
    with (opener or _safe_open)(request, timeout=15) as response:
        if getattr(response, "status", 200) != 200:
            raise ValueError("NON_200_RESPONSE")
        final_url = response.geturl()
        if final_url != url:
            raise ValueError("SOURCE_REDIRECT_NOT_ALLOWED")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("OVERSIZED_RESPONSE")
    stamp = collected or datetime.now(timezone.utc).isoformat()
    report = normalize(raw, stamp)
    if report["match_id"] != match_id:
        raise ValueError("MATCH_ID_RESPONSE_MISMATCH")
    return raw, report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--match-id", type=int, required=True)
    p.add_argument("--output-dir", required=True)
    args = p.parse_args()
    raw, report = fetch_match(args.match_id)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / ("openligadb_" + str(args.match_id) + ".json")).write_bytes(raw)
    (output / ("openligadb_" + str(args.match_id) + "_provenance.json")).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"match_id": args.match_id, "source_sha256": report["source_sha256"],
                      "independently_verified": False, "authenticated_samples": 0}))

if __name__ == "__main__":
    main()
