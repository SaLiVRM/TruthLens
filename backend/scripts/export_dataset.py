"""从数据库导出原始文本数据集（供标注 / 小模型训练，见 guidance2.0）。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select, text  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models.article import Article  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=2000)
    p.add_argument("-o", "--output", type=str, default="dataset_raw.json")
    args = p.parse_args()

    db = SessionLocal()
    try:
        db.execute(text("USE truthlens;"))
        lim = max(1, args.limit)
        rows = db.execute(select(Article).order_by(Article.id.desc()).limit(lim)).scalars().all()
        data = [{"text": a.content, "source": a.source, "title": a.title, "url": a.url} for a in rows]
    finally:
        db.close()

    out = Path(args.output)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(data)} rows -> {out.resolve()}")


if __name__ == "__main__":
    main()
