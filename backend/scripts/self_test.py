import json
import urllib.request

BASE = "http://127.0.0.1:8089"


def get(path: str, timeout: int = 30):
    url = BASE + path
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.getcode(), json.loads(r.read().decode("utf-8"))


def post(path: str, data=None, timeout: int = 60):
    url = BASE + path
    if data is None:
        payload = b""
    else:
        payload = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.getcode(), json.loads(r.read().decode("utf-8"))


def expect(cond: bool, msg: str):
    if not cond:
        raise AssertionError(msg)


def main():
    checks: list[str] = []

    # 1. health
    code, body = get("/health")
    expect(code == 200 and body.get("ok") is True, "health failed")
    checks.append("health ok")

    # 2. articles list
    code, body = get("/api/articles?page=1&page_size=5&risk=high")
    expect(code == 200 and "items" in body and body["items"], "list missing items")
    expect("fake_score" in body["items"][0] and "bucket" in body["items"][0], "list missing fake_score/bucket")
    checks.append("articles list ok")
    aid = int(body["items"][0]["id"])

    # 3. article detail
    code, body = get(f"/api/articles/{aid}")
    expect(code == 200 and body.get("id") == aid, "detail id failed")
    expect("extraction" in body and "score" in body, "detail missing extraction/score")
    checks.append("article detail ok")

    # 3b. article content
    code, body = get(f"/api/articles/{aid}/content")
    expect(code == 200 and body.get("content") is not None and body.get("id") == aid, "content endpoint failed")
    checks.append("article content ok")

    # 4. extraction pipeline
    code, _ = post(f"/api/articles/{aid}/extract", {})
    expect(code == 200, "extract post failed")
    code, body = get(f"/api/articles/{aid}/extractions")
    expect(code == 200 and "events" in body, "extractions get failed")
    checks.append("extract/extractions ok")

    # 5. scoring pipeline
    code, _ = post(f"/api/articles/{aid}/score", {})
    expect(code == 200, "score post failed")
    code, body = get(f"/api/articles/{aid}/score")
    expect(code == 200 and body.get("fake_score") is not None and body.get("bucket"), "score get failed")
    checks.append("score ok")

    # 6. reanalyze alias
    code, body = post(f"/api/articles/{aid}/reanalyze", {})
    expect(code == 200 and body.get("article_id") == aid, "reanalyze post failed")
    checks.append("reanalyze ok")

    # 7. related
    code, body = get(f"/api/articles/{aid}/related")
    expect(code == 200 and "related" in body, "related failed")
    checks.append("related ok")

    # 8. compare (GET)
    code, blist = get("/api/articles?page=1&page_size=3")
    ids = [int(x["id"]) for x in blist["items"][:3]]
    expect(len(ids) >= 1, "need at least 1 article for compare")
    if len(ids) >= 2:
        q = ",".join(str(i) for i in ids[:2])
        code, body = get(f"/api/compare?ids={q}")
        expect(code == 200 and "items" in body and "ranking" in body, "compare get failed")
        expect(body.get("items") and "score" in body["items"][0], "compare item missing score")
    checks.append("compare get ok")

    # 9. stats/map
    code, body = get("/api/stats/map")
    expect(code == 200 and "items" in body, "stats/map failed")
    checks.append("stats/map ok")

    # 10. analyze (POST text)
    code, body = post(
        "/api/analyze",
        {"text": "TruthLens self-test: China policy discussion in Beijing, March 2026."},
    )
    expect(
        code == 200
        and body.get("fake_score") is not None
        and body.get("risk_level")
        and "summary" in body,
        "analyze post failed",
    )
    checks.append("analyze ok")

    # 11. compare POST
    code, body = post(
        "/api/compare",
        {
            "items": [
                "TruthLens compare A: Election news in Taiwan region April 2026.",
                "TruthLens compare B: Election coverage from multiple outlets in Taiwan region.",
            ]
        },
    )
    expect(
        code == 200
        and body.get("ranking")
        and body.get("same_event") is not None
        and len(body.get("items", [])) >= 2,
        "compare post failed",
    )
    checks.append("compare post ok")

    # 12. edge alerts (should not crash; webhook may be missing)
    code, body = post("/api/edge/alerts", {"article_id": aid, "bucket": "high_risk", "message": "test alert"})
    expect(code == 200 and "ok" in body, "edge/alerts failed")
    checks.append("edge/alerts ok")

    print("ALL_OK")
    for c in checks:
        print("-", c)


if __name__ == "__main__":
    main()

