from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import requests


BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8089").rstrip("/")
DINGTALK_WEBHOOK_URL = os.getenv("DINGTALK_WEBHOOK_URL", "")
EDGE_SHARED_SECRET = os.getenv("EDGE_SHARED_SECRET", "")
NODE_ID = os.getenv("EDGE_NODE_ID", "edge-local-1")

ALERT_MIN_INTERVAL_SECONDS = int(os.getenv("ALERT_MIN_INTERVAL_SECONDS", "600"))
LOW_RISK_SAFETY = os.getenv("LOW_RISK_SAFETY", "0") == "1"

cache_path = Path(__file__).resolve().parent / "edge_alerts_cache.json"


@dataclass
class ArticleBrief:
    id: int
    title: str
    source: str
    fake_score: float | None
    bucket: str | None
    url: str | None


def _load_cache() -> dict[str, Any]:
    if not cache_path.exists():
        return {"sent_article_ids": [], "last_sent_at": None}
    try:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return {"sent_article_ids": [], "last_sent_at": None}


def _save_cache(cache: dict[str, Any]) -> None:
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def _dingtalk_send(message: str) -> None:
    if not DINGTALK_WEBHOOK_URL:
        raise RuntimeError("缺少 DINGTALK_WEBHOOK_URL，无法推送钉钉")

    payload = {"msgtype": "text", "text": {"content": message}}
    r = requests.post(DINGTALK_WEBHOOK_URL, json=payload, timeout=20)
    r.raise_for_status()


def _post_heartbeat(alerts_increment: int, processed_increment: int) -> None:
    url = f"{BACKEND_BASE_URL}/api/edge/heartbeat"
    headers = {"Content-Type": "application/json"}
    if EDGE_SHARED_SECRET:
        headers["X-Edge-Secret"] = EDGE_SHARED_SECRET
    body = {
        "node_id": NODE_ID,
        "alerts_increment": alerts_increment,
        "processed_increment": processed_increment,
    }
    r = requests.post(url, json=body, headers=headers, timeout=15)
    r.raise_for_status()


def _backend_forward(message: str, payload: dict[str, Any]) -> None:
    # 如果后端也有 webhook，可调用 /api/edge/alerts 进行转发
    url = f"{BACKEND_BASE_URL}/api/edge/alerts"
    headers = {}
    if EDGE_SHARED_SECRET:
        headers["X-Edge-Secret"] = EDGE_SHARED_SECRET
    payload2 = dict(payload)
    payload2.setdefault("message", message)
    r = requests.post(url, json=payload2, headers=headers, timeout=25)
    r.raise_for_status()


def fetch_high_risk(page_size: int = 50) -> list[ArticleBrief]:
    # 注意：后端 list 里 risk=high_risk 会使用 bucket 过滤
    url = f"{BACKEND_BASE_URL}/api/articles"
    params = {"page": 1, "page_size": page_size, "risk": "high_risk"}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    items = data.get("items") or []
    out: list[ArticleBrief] = []
    for it in items:
        out.append(
            ArticleBrief(
                id=int(it["id"]),
                title=str(it.get("title") or ""),
                source=str(it.get("source") or ""),
                fake_score=it.get("fake_score"),
                bucket=it.get("bucket"),
                url=str(it.get("url") or ""),
            )
        )
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="只打印，不推送")
    parser.add_argument("--max", type=int, default=10, help="最多推送多少条（避免刷屏）")
    args = parser.parse_args()

    cache = _load_cache()
    sent = set(cache.get("sent_article_ids") or [])
    last_sent_at = cache.get("last_sent_at")
    if last_sent_at:
        try:
            last_sent_ts = datetime.fromisoformat(last_sent_at).timestamp()
        except Exception:
            last_sent_ts = 0
    else:
        last_sent_ts = 0

    now_ts = time.time()
    if not LOW_RISK_SAFETY and now_ts - last_sent_ts < ALERT_MIN_INTERVAL_SECONDS and not args.dry_run:
        print(f"[edge] 距离上次告警不足 {ALERT_MIN_INTERVAL_SECONDS}s，跳过推送。")
        return

    high_risk = fetch_high_risk()
    to_send: list[ArticleBrief] = [a for a in high_risk if a.id not in sent]

    print(f"[edge] fetched high_risk={len(high_risk)}, new={len(to_send)}")
    if not to_send:
        return

    to_send = to_send[: max(1, min(args.max, len(to_send)))]

    sent_any = False
    for a in to_send:
        fs_100 = round(float(a.fake_score) * 100, 1) if a.fake_score is not None else None
        msg = (
            f"TruthLens 高风险\n标题：{a.title}\n风险等级：{a.bucket}\nFakeScore：{fs_100}\n"
            f"来源：{a.source}\n链接：{a.url}"
        )
        print("[edge] ALERT:", a.id, a.title)
        if args.dry_run:
            continue

        # 优先直连钉钉；若没有 webhook，则回退走后端转发
        try:
            _dingtalk_send(msg)
        except Exception:
            _backend_forward(
                msg,
                payload={
                    "article_id": a.id,
                    "bucket": a.bucket,
                    "title": a.title,
                    "url": a.url,
                    "fake_score": fs_100,
                    "message": msg,
                },
            )

        sent_any = True
        sent.add(a.id)
        cache["sent_article_ids"] = sorted(list(sent))

    if sent_any and not args.dry_run:
        cache["last_sent_at"] = datetime.utcnow().isoformat()
        _save_cache(cache)
        try:
            _post_heartbeat(alerts_increment=len(to_send), processed_increment=len(high_risk))
        except Exception as ex:
            print("[edge] heartbeat failed:", ex)


if __name__ == "__main__":
    main()

