from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        ok = False
    return {"ok": True, "database": ok}
