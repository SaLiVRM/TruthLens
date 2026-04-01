"""聚合大屏所需统计（MVP：最近 N 条已评分文章）。"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.extraction import Extraction
from app.models.edge_node import EdgeNodeStatus
from app.models.media_trust import MediaTrust
from app.models.score import Score

LIMIT = 400


def build_dashboard_summary(db: Session) -> dict[str, Any]:
    rows = db.execute(
        select(Article, Score, Extraction.events_json)
        .join(Score, Score.article_id == Article.id)
        .join(Extraction, Extraction.article_id == Article.id, isouter=True)
        .order_by(Article.id.desc())
        .limit(LIMIT)
    ).all()

    if not rows:
        return _empty_payload()

    trust_rows = db.execute(select(MediaTrust)).scalars().all()
    trust_map = {t.source_key: float(t.trust_score) for t in trust_rows}

    # —— 全球分布（国家码 → 数量与均分）
    geo: dict[str, dict[str, Any]] = {}
    # —— 风险趋势：按日
    by_day: dict[date, list[float]] = defaultdict(list)
    # —— 话题：event_type 随周
    topic_by_week: dict[tuple[int, int], Counter[str]] = defaultdict(Counter)
    # —— 媒体
    by_source: dict[str, list[float]] = defaultdict(list)
    # —— 语义 S、一致性 C 列表
    sem_vals: list[float] = []
    con_vals: list[float] = []
    titles_for_kw: list[str] = []
    high_risk_candidates: list[dict[str, Any]] = []

    location_to_country = {
        "beijing": "CN",
        "shanghai": "CN",
        "xinjiang": "CN",
        "tibet": "CN",
        "guangzhou": "CN",
        "shenzhen": "CN",
        "chongqing": "CN",
        "wuhan": "CN",
        "sichuan": "CN",
        "hubei": "CN",
        "guangdong": "CN",
        "hong kong": "HK",
        "macau": "MO",
        "taiwan": "TW",
    }

    for a, s, ev_json in rows:
        fs = float(s.fake_score)
        titles_for_kw.append(a.title or "")
        dt = a.published_at or a.ingested_at
        if dt:
            d = dt.date() if hasattr(dt, "date") else dt
            by_day[d].append(fs)
            iy, iw, _ = dt.isocalendar()
            topic = "unknown"
            if ev_json:
                try:
                    evs = json.loads(ev_json) if ev_json else []
                    ev0 = evs[0] if evs else {}
                    topic = str(ev0.get("event_type") or "unknown")
                    for loc in ev0.get("locations") or []:
                        cn = location_to_country.get(str(loc).strip().lower())
                        if cn:
                            if cn not in geo:
                                geo[cn] = {"count": 0, "score_sum": 0.0}
                            geo[cn]["count"] += 1
                            geo[cn]["score_sum"] += fs
                except Exception:
                    pass
            topic_by_week[(iy, iw)].update([topic])

        src = (a.source or "unknown").strip() or "unknown"
        by_source[src].append(fs)

        if s.components_json:
            try:
                comp = json.loads(s.components_json)
                sem_vals.append(float(comp.get("semantic_hype") or 0))
                con_vals.append(float(comp.get("consistency_risk") or 0))
            except Exception:
                pass

        high_risk_candidates.append(
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "source": a.source,
                "fake_score": round(fs * 100, 1),
                "bucket": s.bucket,
            }
        )

    geo_items = [
        {
            "country": c,
            "count": v["count"],
            "avg_fake_score_100": round((v["score_sum"] / max(v["count"], 1)) * 100, 1),
        }
        for c, v in geo.items()
    ]
    geo_items.sort(key=lambda x: x["count"], reverse=True)

    trend_days = sorted(by_day.keys())[-30:]
    risk_trend = [
        {
            "date": str(d),
            "avg_fake_score_100": round(sum(by_day[d]) / len(by_day[d]) * 100, 1),
            "count": len(by_day[d]),
        }
        for d in trend_days
    ]

    topic_trend_raw = sorted(topic_by_week.keys())[-12:]
    topic_keys: set[str] = set()
    for y, w in topic_trend_raw:
        topic_keys.update(topic_by_week[(y, w)].keys())
    topic_keys = set(list(topic_keys)[:6])
    hotspot_series: list[dict[str, Any]] = []
    for tk in topic_keys:
        hotspot_series.append(
            {
                "topic": tk,
                "points": [
                    {"week": f"{y}-W{w:02d}", "count": topic_by_week[(y, w)].get(tk, 0)}
                    for y, w in topic_trend_raw
                ],
            }
        )

    media_rank = [
        {"source": k, "avg_fake_score_100": round(sum(v) / len(v) * 100, 1), "count": len(v)}
        for k, v in by_source.items()
    ]
    media_rank.sort(key=lambda x: x["count"], reverse=True)
    media_rank = media_rank[:20]

    def source_key_norm(name: str) -> str:
        sl = name.lower()
        if "reuters" in sl:
            return "reuters"
        if "associated press" in sl or re.search(r"\bap\b", sl):
            return "ap"
        if "bbc" in sl:
            return "bbc"
        if "cnn" in sl:
            return "cnn"
        return "unknown"

    scatter: list[dict[str, Any]] = []
    for m in media_rank[:12]:
        key = source_key_norm(m["source"])
        scatter.append(
            {
                "source": m["source"],
                "trust": trust_map.get(key, 0.5),
                "avg_risk_100": m["avg_fake_score_100"],
                "count": m["count"],
            }
        )

    pie_bins = {"low": 0, "mid": 0, "high": 0}
    for v in sem_vals:
        if v < 0.45:
            pie_bins["low"] += 1
        elif v < 0.62:
            pie_bins["mid"] += 1
        else:
            pie_bins["high"] += 1
    semantic_pie = [{"name": k, "value": v} for k, v in pie_bins.items() if v > 0]

    hist_bins = [0, 0, 0, 0, 0]
    for v in con_vals:
        idx = min(int(v * 5), 4)
        hist_bins[idx] += 1
    consistency_hist = {"bins": ["0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1"], "counts": hist_bins}

    word_freq: Counter[str] = Counter()
    for t in titles_for_kw:
        for w in re.findall(r"[A-Za-z]{4,}|[\u4e00-\u9fff]{2,}", t.lower()):
            if len(w) > 2:
                word_freq[w] += 1
    word_cloud = [{"text": w, "count": c} for w, c in word_freq.most_common(40)]

    high_risk_candidates.sort(key=lambda x: x["fake_score"], reverse=True)
    high_risk_scroll = [x for x in high_risk_candidates if x["bucket"] == "high_risk"][:15]

    # 传播图：来源两两共现在高分文章（简化）
    hr_sources = [x["source"] for x in high_risk_candidates if x["bucket"] == "high_risk"][:80]
    edge_w: Counter[tuple[str, str]] = Counter()
    for i in range(len(hr_sources) - 1):
        a, b = sorted([hr_sources[i], hr_sources[i + 1]])
        if a != b:
            edge_w[(a, b)] += 1
    graph_edges = [{"from": a, "to": b, "weight": w} for (a, b), w in edge_w.most_common(20)]
    graph_nodes = list({e["from"] for e in graph_edges} | {e["to"] for e in graph_edges})

    n_hr = sum(1 for x in high_risk_candidates if x["bucket"] == "high_risk")
    top_geo = ", ".join(x["country"] for x in geo_items[:3]) or "（暂无）"
    ai_summary = (
        f"近期样本 {len(rows)} 篇已评分稿件中，高风险 {n_hr} 篇。"
        f" 主要地理提及集中在 {top_geo}。"
    )
    ai_advice = [
        "关注跨国媒体对同一地理实体报道的措辞差异。",
        "对 semantic hype 偏高稿件优先人工复核。",
        "边缘节点可对 FakeScore 阈值自动告警联动复核。",
    ]

    now = datetime.utcnow()
    edge_rows = db.execute(select(EdgeNodeStatus)).scalars().all()
    edge_nodes = [
        {
            "node_id": er.node_id,
            "online": (now - er.last_seen).total_seconds() < 600,
            "last_seen": er.last_seen.isoformat() if er.last_seen else None,
            "alerts_today": er.alerts_today,
            "processed_today": er.processed_today,
        }
        for er in edge_rows
    ]

    return {
        "updated_at": datetime.utcnow().isoformat() + "Z",
        "edge_nodes": edge_nodes,
        "geo_map": geo_items,
        "risk_trend": risk_trend,
        "hotspot_series": hotspot_series,
        "media_rank": media_rank,
        "trust_vs_risk": scatter,
        "semantic_pie": semantic_pie,
        "consistency_hist": consistency_hist,
        "word_cloud": word_cloud,
        "high_risk_list": high_risk_scroll,
        "propagation": {"nodes": graph_nodes, "edges": graph_edges},
        "ai_summary": ai_summary,
        "ai_advice": ai_advice,
    }


def _empty_payload() -> dict[str, Any]:
    return {
        "updated_at": datetime.utcnow().isoformat() + "Z",
        "edge_nodes": [],
        "geo_map": [],
        "risk_trend": [],
        "hotspot_series": [],
        "media_rank": [],
        "trust_vs_risk": [],
        "semantic_pie": [],
        "consistency_hist": {"bins": [], "counts": []},
        "word_cloud": [],
        "high_risk_list": [],
        "propagation": {"nodes": [], "edges": []},
        "ai_summary": "暂无足够已评分数据。",
        "ai_advice": ["请先入库并完成评分。"],
    }
