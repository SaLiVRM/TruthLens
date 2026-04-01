from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.article import Article
from app.models.extraction import Extraction


# 经济友好版：在你还没开通 Qwen API 的情况下，先跑通数据流。
# 一旦你买好 API，只需要把 LLM_MODE 改成 dashscope，并补上密钥即可切换到真实抽取。


LOCATION_CANDIDATES = [
    "Beijing",
    "Shanghai",
    "Hong Kong",
    "Macau",
    "Taiwan",
    "Xinjiang",
    "Tibet",
    "Guangzhou",
    "Shenzhen",
    "Chongqing",
    "Wuhan",
    "Sichuan",
    "Hubei",
    "Guangdong",
]

MONTHS = {
    "January": "01",
    "February": "02",
    "March": "03",
    "April": "04",
    "May": "05",
    "June": "06",
    "July": "07",
    "August": "08",
    "September": "09",
    "October": "10",
    "November": "11",
    "December": "12",
}


def _extract_locations(text: str) -> list[str]:
    text_low = text
    hits: list[str] = []
    for loc in LOCATION_CANDIDATES:
        if loc.lower() in text_low.lower():
            hits.append(loc)
    # 去重保持顺序
    seen: set[str] = set()
    out: list[str] = []
    for h in hits:
        if h not in seen:
            out.append(h)
            seen.add(h)
    return out


def _extract_dates(text: str) -> list[str]:
    # 兼容两种常见写法：
    # 1) 2026-03-28
    # 2) March 28, 2026
    dates: list[str] = []

    iso = re.findall(r"(20\\d{2}-\\d{2}-\\d{2})", text)
    dates.extend(iso)

    month_hits = re.findall(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\\s+(\\d{1,2})(?:,\\s*(20\\d{2}))?",
        text,
        flags=re.IGNORECASE,
    )
    for m, d, y in month_hits:
        m_norm = MONTHS.get(m.capitalize())
        if not m_norm:
            continue
        # 若缺年份，用空字符串占位（展示时可提示不确定）
        year = y or ""
        if year:
            dates.append(f"{year}-{m_norm}-{int(d):02d}")
        else:
            dates.append(f"{m_norm}-{int(d):02d}")

    # 去重
    seen: set[str] = set()
    out: list[str] = []
    for dt in dates:
        if dt not in seen:
            out.append(dt)
            seen.add(dt)
    return out


def _extract_participants(text: str) -> list[str]:
    # 抓取 “数字 + 人/人群” 形式；如果没有就空数组
    # e.g. "5000 protesters" / "1,200 people"
    participants: list[str] = []
    nums = re.findall(r"(\\d{1,3}(?:,\\d{3})*|\\d+)\\s*(?:people|protesters|participants|attendees)?", text, flags=re.IGNORECASE)
    for n in nums:
        # 过滤空
        if not n:
            continue
        # 避免把年份等误当成参与者：这里简单控制长度
        if len(n.replace(",", "")) <= 6:
            participants.append(n)
    # 去重
    seen: set[str] = set()
    out: list[str] = []
    for p in participants:
        if p not in seen:
            out.append(p)
            seen.add(p)
    # 最多保留 3 个
    return out[:3]


def _extract_claims(text: str, max_claims: int = 3) -> list[str]:
    # 取前几句作为 claim（省事、够用演示）
    cleaned = re.sub(r"\\s+", " ", text).strip()
    if not cleaned:
        return []
    # 简单按句号/问号/感叹号切
    parts = re.split(r"[.!?]\\s+", cleaned)
    claims = [p.strip() for p in parts if p.strip()]
    return claims[:max_claims]


def _mock_extract_events(article: Article) -> dict[str, Any]:
    base_text = f"{article.title}\\n{article.content}".strip()
    locations = _extract_locations(base_text)
    dates = _extract_dates(base_text)
    participants = _extract_participants(base_text)
    claims = _extract_claims(base_text)

    # event_type 的策略也先做成简单可解释的规则
    tl = base_text.lower()
    if "protest" in tl or "demonstration" in tl:
        event_type = "protest"
    elif "election" in tl:
        event_type = "election"
    else:
        event_type = "unknown"

    events = [
        {
            "event_type": event_type,
            "locations": locations,
            "dates": dates,
            "participants": participants,
            "claims": claims,
        }
    ]
    return {"events": events, "mode": "mock"}


def extract_and_upsert(db: Session, article: Article) -> tuple[bool, str]:
    """
    返回 (is_updated, model_name)
    """
    settings = get_settings()
    mode = (settings.llm_mode or "mock").lower().strip()

    if mode == "mock":
        extracted = _mock_extract_events(article)
        model_name = "mock"
    else:
        # 真实抽取：默认走 DashScope（OpenAI 兼容模式）
        if mode not in ("dashscope", "dash_scope", "alibaba", "openai_compatible"):
            raise RuntimeError(f"未知 LLM_MODE: {mode}")
        extracted, model_name = _dashscope_extract_events(article)

    events = extracted.get("events") or []
    events_json = json.dumps(events, ensure_ascii=False)

    now = datetime.utcnow()
    existing = db.execute(select(Extraction).where(Extraction.article_id == article.id)).scalar_one_or_none()
    if existing:
        existing.events_json = events_json
        existing.model = model_name
        existing.updated_at = now
        db.commit()
        return True, model_name

    db.add(
        Extraction(
            article_id=article.id,
            events_json=events_json,
            model=model_name,
            created_at=now,
            updated_at=now,
        )
    )
    db.commit()
    return False, model_name


def _dashscope_extract_events(article: Article) -> tuple[dict[str, Any], str]:
    settings = get_settings()
    if not settings.dashscope_api_key:
        raise RuntimeError("已切换 LLM_MODE=dashscope，但未配置 DASHSCOPE_API_KEY")

    base_url = settings.dashscope_base_url.rstrip("/")
    url = f"{base_url}/chat/completions"

    model = settings.llm_model
    temperature = settings.llm_temperature

    # 为了减少解析失败：强约束模型“只输出 JSON”。
    # 同时使用短字段，避免长上下文导致输出偏离。
    prompt = (
        "你是一名新闻事实抽取助手。请从输入新闻中抽取结构化信息。"
        "只允许输出合法 JSON（不要用代码块，不要输出任何额外文字）。\n\n"
        "输出 JSON Schema：\n"
        "{\n"
        '  "events": [\n'
        "    {\n"
        '      "event_type": string,\n'
        '      "locations": string[],\n'
        '      "dates": string[],\n'
        '      "participants": string[],\n'
        '      "claims": string[]\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "抽取规则：\n"
        "- event_type：优先用简单类型（protest/election/accident/war/economy/other/unknown）。\n"
        "- locations：只写地点名称（可中英文混写）。\n"
        "- dates：写成 ISO 日期（如 2026-03-29）或原文可解析的日期片段（如 March 29, 2026）；不确定就留空。\n"
        "- participants：写数字与人群短语（如 5000, protesters；最多 3 条）。\n"
        "- claims：从正文抽取最重要的 1–3 条可验证陈述（短句）。\n"
    )

    content = f"标题：{article.title}\n正文：{article.content[:6000]}"

    messages = [
        {"role": "system", "content": "只输出 JSON。"},
        {"role": "user", "content": prompt + "\n\n新闻输入：\n" + content},
    ]

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }

    headers = {"Authorization": f"Bearer {settings.dashscope_api_key}"}

    def _parse_json_like(text: str) -> dict[str, Any]:
        # 兜底：如果模型输出了多余文本，尝试截取第一段 JSON。
        s = text.strip()
        try:
            return json.loads(s)
        except Exception:
            pass

        first = s.find("{")
        last = s.rfind("}")
        if first != -1 and last != -1 and last > first:
            frag = s[first : last + 1]
            return json.loads(frag)
        raise

    def _try(temperature_override: float | None = None) -> dict[str, Any]:
        p = dict(payload)
        if temperature_override is not None:
            p["temperature"] = temperature_override
        r = httpx.post(url, headers=headers, json=p, timeout=60.0)
        r.raise_for_status()
        data = r.json()
        content_text = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        # 有些模型可能会多输出空格/换行
        content_text = content_text.strip()
        return _parse_json_like(content_text)

    # 首次尝试，失败则再试一次（降温）
    try:
        out = _try()
    except Exception:
        out = _try(temperature_override=0.1)

    # 兜底：如果 JSON 里没有 events 字段，包一层
    if not isinstance(out, dict) or "events" not in out:
        out = {"events": [{"event_type": "unknown", "locations": [], "dates": [], "participants": [], "claims": []}]}

    return {"events": out.get("events") or [], "mode": "dashscope"}, model

