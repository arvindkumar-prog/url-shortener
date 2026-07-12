from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime
import random
import string
import json
from app.database import get_db
from app import models, schemas
from app.config import BASE_URL, REDIS_URL
from app.routers.users import get_current_user

router = APIRouter(tags=["urls"])

# Redis client — optional
try:
    import redis
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    redis_client.ping()
    print("✅ Redis connected")
except Exception:
    redis_client = None
    print("⚠️ Redis not available — caching disabled")

# Generate short code
def generate_short_code(length: int = 7) -> str:
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

# Background task — increment click count
def increment_clicks(url_id: int, db: Session):
    url = db.query(models.URL).filter(models.URL.id == url_id).first()
    if url:
        url.clicks += 1
        db.commit()

# Create short URL
@router.post("/shorten", response_model=schemas.URLResponse)
def shorten_url(
    url_data: schemas.URLCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    short_code = url_data.custom_code or generate_short_code()

    existing = db.query(models.URL).filter(
        models.URL.short_code == short_code
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Short code already taken")

    new_url = models.URL(
        original_url=url_data.original_url,
        short_code=short_code,
        owner_id=current_user.id
    )
    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    # Cache if Redis available
    if redis_client:
        try:
            redis_client.setex(f"url:{short_code}", 300, new_url.original_url)
        except Exception:
            pass

    return {
        **new_url.__dict__,
        "short_url": f"{BASE_URL}/{short_code}"
    }

# Redirect endpoint
@router.get("/my/urls", response_model=list[schemas.URLResponse])
def get_my_urls(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    urls = db.query(models.URL).filter(
        models.URL.owner_id == current_user.id
    ).all()
    return [
        {**url.__dict__, "short_url": f"{BASE_URL}/{url.short_code}"}
        for url in urls
    ]

# Get URL stats
@router.get("/stats/{short_code}", response_model=schemas.URLStats)
def get_url_stats(
    short_code: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    url = db.query(models.URL).filter(
        models.URL.short_code == short_code,
        models.URL.owner_id == current_user.id
    ).first()
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    return url

# Delete URL
@router.delete("/{short_code}")
def delete_url(
    short_code: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    url = db.query(models.URL).filter(
        models.URL.short_code == short_code,
        models.URL.owner_id == current_user.id
    ).first()
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")

    if redis_client:
        try:
            redis_client.delete(f"url:{short_code}")
        except Exception:
            pass

    url.is_active = False
    db.commit()
    return {"message": "URL deleted successfully"}

# Redirect — must be last (catches all /{short_code})
@router.get("/{short_code}")
def redirect_url(
    short_code: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    # Check Redis cache first
    if redis_client:
        try:
            cached_url = redis_client.get(f"url:{short_code}")
            if cached_url:
                url = db.query(models.URL).filter(
                    models.URL.short_code == short_code
                ).first()
                if url:
                    background_tasks.add_task(increment_clicks, url.id, db)
                return RedirectResponse(url=cached_url, status_code=302)
        except Exception:
            pass

    # Cache miss — check DB
    url = db.query(models.URL).filter(
        models.URL.short_code == short_code
    ).first()

    if not url or not url.is_active:
        raise HTTPException(status_code=404, detail="URL not found")

    if url.expires_at and url.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="URL has expired")

    if redis_client:
        try:
            redis_client.setex(f"url:{short_code}", 300, url.original_url)
        except Exception:
            pass

    background_tasks.add_task(increment_clicks, url.id, db)
    return RedirectResponse(url=url.original_url, status_code=302)