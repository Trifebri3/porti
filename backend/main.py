import io
import os
import uuid
import asyncio
from datetime import datetime, timezone
from typing import List, Optional
from contextlib import asynccontextmanager
from PIL import Image, ImageOps

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, PlainTextResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, joinedload
from apscheduler.schedulers.asyncio import AsyncIOScheduler

load_dotenv()

from database import Base, engine, get_db, SessionLocal, DATABASE_URL, MYSQL_DATABASE
from models import User, PortfolioItem, Evidence, LinkedInPost, TrainingSample, TrainedModelRun
from schemas import (
    PortfolioItemCreate,
    PortfolioItemUpdate,
    PortfolioItemOut,
    CanvasPositionUpdate,
    EvidenceOut,
    AIRebrandRequest,
    AIRebrandResponse,
    AIGeneratePostRequest,
    AIGeneratePostResponse,
    AISmartIntakeRequest,
    AISmartIntakeResponse,
    LinkedInPostCreate,
    LinkedInPostUpdate,
    LinkedInPostOut,
    SettingsPayload,
    TrainingSampleCreate,
    TrainingSampleOut,
    TrainModelRequest,
    TrainedModelRunOut,
    CustomPredictRequest,
    RegisterRequest,
    LoginRequest,
    UserOut,
    AuthResponse,
)
from services.settings_service import get_all_settings, set_settings
from services.ai_service import (
    check_ollama_status,
    check_gemini_status,
    rebrand_to_professional,
    generate_linkedin_post,
    smart_intake_and_expand,
)
from services.linkedin_service import (
    get_linkedin_status,
    build_oauth_url,
    exchange_code_for_token,
    publish_post_to_linkedin,
)
from services.seed_service import seed_initial_data
from services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    seed_default_user,
    get_current_user,
)
from services.trainer_service import (
    seed_training_samples,
    import_samples_from_portfolio,
    get_custom_model_status,
    train_custom_model,
    predict_category,
    generate_post_with_custom_model,
    generate_rebrand_with_custom_model,
    export_jsonl_dataset,
    export_ollama_modelfile,
    export_lora_training_script,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

scheduler = AsyncIOScheduler()


async def process_scheduled_linkedin_posts():
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        due_posts = (
            db.query(LinkedInPost)
            .filter(
                LinkedInPost.status == "scheduled",
                LinkedInPost.scheduled_at.isnot(None),
                LinkedInPost.scheduled_at <= now,
            )
            .all()
        )
        for post in due_posts:
            await publish_post_to_linkedin(db, post, UPLOADS_DIR)
    except Exception as exc:
        print(f"[Scheduler] Error processing scheduled posts: {exc}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_user(db)
        seed_initial_data(db)
        seed_training_samples(db)
    finally:
        db.close()

    scheduler.add_job(process_scheduled_linkedin_posts, "interval", seconds=30, id="linkedin_autopost_job", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="PortoPulse API",
    description="Interactive Portfolio Spreadsheet-Canvas, Dual AI (Local Ollama + Gemini), & LinkedIn Auto-Post Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")


# ==================== AUTHENTICATION ====================
@app.post("/api/auth/register", response_model=AuthResponse)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email sudah terdaftar. Silakan login.")
    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role="owner",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    # Sync profile_name setting on first custom registration
    set_settings(db, {"profile_name": user.full_name, "profile_email": user.email})
    token = create_access_token(user)
    return AuthResponse(access_token=token, user=user)


@app.post("/api/auth/login", response_model=AuthResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email atau password salah.")
    token = create_access_token(user)
    return AuthResponse(access_token=token, user=user)


@app.get("/api/auth/me", response_model=UserOut)
def auth_me(current_user: User = Depends(get_current_user)):
    return current_user


# ==================== HEALTH & STATS ====================
@app.get("/api/health")
async def health_check(db: Session = Depends(get_db)):
    ollama = await check_ollama_status(db)
    gemini = await check_gemini_status(db)
    linkedin = get_linkedin_status(db)
    custom_model = get_custom_model_status(db)
    return {
        "status": "ok",
        "database": {
            "engine": "mysql" if DATABASE_URL.startswith("mysql") else "sqlite",
            "name": MYSQL_DATABASE if DATABASE_URL.startswith("mysql") else "portopulse.db",
        },
        "ollama": ollama,
        "gemini": gemini,
        "linkedin": linkedin,
        "custom_model": custom_model,
    }


@app.get("/api/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    items = db.query(PortfolioItem).all()
    posts = db.query(LinkedInPost).all()
    evidences_count = db.query(Evidence).count()
    counts = {
        "achievement": sum(1 for i in items if i.category == "achievement"),
        "campus_pro": sum(1 for i in items if i.category == "campus_pro"),
        "real_project": sum(1 for i in items if i.category == "real_project"),
        "pro_activity": sum(1 for i in items if i.category == "pro_activity"),
        "social_impact": sum(1 for i in items if i.category == "social_impact"),
        "other_activity": sum(1 for i in items if i.category == "other_activity"),
    }
    return {
        "total_items": len(items),
        "counts": counts,
        "total_evidences": evidences_count,
        "posts_posted": sum(1 for p in posts if p.status == "posted"),
        "posts_scheduled": sum(1 for p in posts if p.status == "scheduled"),
        "posts_draft": sum(1 for p in posts if p.status == "draft"),
    }


# ==================== PORTFOLIO ITEMS ====================
@app.get("/api/items", response_model=List[PortfolioItemOut])
def list_items(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(PortfolioItem).options(joinedload(PortfolioItem.evidences))
    if category and category != "all":
        q = q.filter(PortfolioItem.category == category)
    items = q.order_by(PortfolioItem.created_at.desc()).all()
    if search:
        s = search.lower()
        items = [
            i for i in items
            if s in (i.title or "").lower()
            or s in (i.subtitle or "").lower()
            or s in (i.organization or "").lower()
            or s in (i.professional_description or "").lower()
            or s in (i.raw_description or "").lower()
            or any(s in t.lower() for t in (i.tech_stack or []))
        ]
    return items


@app.post("/api/items", response_model=PortfolioItemOut)
def create_item(payload: PortfolioItemCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = PortfolioItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/items/{item_id}", response_model=PortfolioItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = (
        db.query(PortfolioItem)
        .options(joinedload(PortfolioItem.evidences))
        .filter(PortfolioItem.id == item_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    return item


@app.put("/api/items/{item_id}", response_model=PortfolioItemOut)
def update_item(item_id: int, payload: PortfolioItemUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return item


@app.patch("/api/items/{item_id}/position", response_model=PortfolioItemOut)
def update_item_position(item_id: int, payload: CanvasPositionUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    item.pos_x = payload.pos_x
    item.pos_y = payload.pos_y
    db.commit()
    db.refresh(item)
    return item


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")
    for ev in item.evidences:
        fpath = os.path.join(UPLOADS_DIR, ev.filename)
        if os.path.exists(fpath):
            try:
                os.remove(fpath)
            except OSError:
                pass
    db.delete(item)
    db.commit()
    return {"deleted": True, "id": item_id}


# ==================== EVIDENCE / PROOF UPLOADS ====================
MAX_IMAGE_SIDE = 1600


async def _save_and_compress_upload(file: UploadFile) -> tuple[str, str, str, int]:
    """Saves an uploaded file; if it's a raster image, auto-orients, resizes (max 1600px), and compresses to WebP."""
    original_name = file.filename or "upload"
    ext = os.path.splitext(original_name)[1].lower()
    mime = (file.content_type or "").lower()
    raw_bytes = await file.read()

    is_raster_image = (
        (mime.startswith("image/") and mime not in ("image/gif", "image/svg+xml"))
        or ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    )

    if is_raster_image:
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                if max(img.size) > MAX_IMAGE_SIDE:
                    img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.Resampling.LANCZOS)
                out_buf = io.BytesIO()
                img.save(out_buf, format="WEBP", quality=80, method=4)
                compressed_bytes = out_buf.getvalue()
                final_bytes = compressed_bytes if len(compressed_bytes) < len(raw_bytes) else raw_bytes
                final_ext = ".webp" if len(compressed_bytes) < len(raw_bytes) else (ext or ".webp")
                unique_name = f"{uuid.uuid4().hex}{final_ext}"
                with open(os.path.join(UPLOADS_DIR, unique_name), "wb") as f:
                    f.write(final_bytes)
                return unique_name, original_name, "image", len(final_bytes)
        except Exception:
            pass

    if mime.startswith("image/") or ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}:
        file_type = "image"
    elif mime == "application/pdf" or ext == ".pdf":
        file_type = "pdf"
    else:
        file_type = "doc"

    unique_name = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOADS_DIR, unique_name), "wb") as f:
        f.write(raw_bytes)
    return unique_name, original_name, file_type, len(raw_bytes)


@app.post("/api/items/{item_id}/evidences", response_model=EvidenceOut)
async def upload_evidence(
    item_id: int,
    file: UploadFile = File(...),
    caption: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")

    unique_name, original_name, file_type, file_size = await _save_and_compress_upload(file)
    ev = Evidence(
        item_id=item_id,
        filename=unique_name,
        original_name=original_name,
        file_url=f"/uploads/{unique_name}",
        file_type=file_type,
        file_size=file_size,
        caption=caption,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@app.post("/api/items/{item_id}/evidences/batch", response_model=List[EvidenceOut])
async def upload_evidences_batch(
    item_id: int,
    files: List[UploadFile] = File(...),
    caption: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")

    created: List[Evidence] = []
    for file in files:
        unique_name, original_name, file_type, file_size = await _save_and_compress_upload(file)
        ev = Evidence(
            item_id=item_id,
            filename=unique_name,
            original_name=original_name,
            file_url=f"/uploads/{unique_name}",
            file_type=file_type,
            file_size=file_size,
            caption=caption,
        )
        db.add(ev)
        created.append(ev)

    db.commit()
    for ev in created:
        db.refresh(ev)
    return created


@app.delete("/api/evidences/{evidence_id}")
def delete_evidence(evidence_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    ev = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Bukti dokumentasi tidak ditemukan")
    fpath = os.path.join(UPLOADS_DIR, ev.filename)
    if os.path.exists(fpath):
        try:
            os.remove(fpath)
        except OSError:
            pass
    db.delete(ev)
    db.commit()
    return {"deleted": True, "id": evidence_id}


# ==================== AI ENGINE (OLLAMA + GEMINI) ====================
@app.get("/api/ai/status")
async def ai_status(db: Session = Depends(get_db)):
    ollama = await check_ollama_status(db)
    gemini = await check_gemini_status(db)
    return {"ollama": ollama, "gemini": gemini}


@app.post("/api/ai/rebrand", response_model=AIRebrandResponse)
async def ai_rebrand(payload: AIRebrandRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    try:
        result = await rebrand_to_professional(
            db=db,
            raw_title=payload.raw_title,
            raw_description=payload.raw_description,
            category=payload.category,
            tech_stack=payload.tech_stack,
            impact_metrics=payload.impact_metrics,
            provider=payload.provider,
            model=payload.model,
            language=payload.language,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai/smart-intake", response_model=AISmartIntakeResponse)
async def ai_smart_intake(payload: AISmartIntakeRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    try:
        return await smart_intake_and_expand(
            db=db,
            raw_input=payload.raw_input,
            provider=payload.provider,
            language=payload.language,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai/generate-post", response_model=AIGeneratePostResponse)
async def ai_generate_post(payload: AIGeneratePostRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == payload.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan")

    related_title = None
    if item.related_project_id:
        rel = db.query(PortfolioItem).filter(PortfolioItem.id == item.related_project_id).first()
        if rel:
            related_title = rel.title

    try:
        result = await generate_linkedin_post(
            db=db,
            item=item,
            related_project_title=related_title,
            provider=payload.provider,
            model=payload.model,
            tone=payload.tone,
            language=payload.language,
            custom_angle=payload.custom_angle,
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==================== LINKEDIN AUTO-POST & OAUTH ====================
@app.get("/api/linkedin/status")
def linkedin_status(db: Session = Depends(get_db)):
    return get_linkedin_status(db)


@app.get("/api/linkedin/auth-url")
def linkedin_auth_url(db: Session = Depends(get_db)):
    try:
        return {"url": build_oauth_url(db)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/linkedin/callback")
async def linkedin_callback(code: Optional[str] = None, error: Optional[str] = None, db: Session = Depends(get_db)):
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    if error or not code:
        return RedirectResponse(url=f"{frontend_url}/?linkedin_auth=error&reason={error or 'missing_code'}")
    try:
        await exchange_code_for_token(db, code)
        return RedirectResponse(url=f"{frontend_url}/?linkedin_auth=success")
    except Exception as exc:
        return RedirectResponse(url=f"{frontend_url}/?linkedin_auth=error&reason={str(exc)}")


@app.get("/api/linkedin/posts", response_model=List[LinkedInPostOut])
def list_linkedin_posts(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(LinkedInPost).order_by(LinkedInPost.created_at.desc()).all()


@app.post("/api/linkedin/posts", response_model=LinkedInPostOut)
async def create_linkedin_post(payload: LinkedInPostCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    status = "draft"
    if payload.scheduled_at and not payload.publish_now:
        status = "scheduled"

    post = LinkedInPost(
        item_id=payload.item_id,
        content=payload.content,
        ai_provider=payload.ai_provider or "manual",
        ai_model=payload.ai_model,
        tone=payload.tone or "professional",
        language=payload.language or "id",
        visibility=payload.visibility or "PUBLIC",
        image_evidence_id=payload.image_evidence_id,
        scheduled_at=payload.scheduled_at,
        status=status,
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    if post.item_id and status in ("draft", "scheduled"):
        item = db.query(PortfolioItem).filter(PortfolioItem.id == post.item_id).first()
        if item and item.linkedin_status != "posted":
            item.linkedin_status = status
            db.commit()

    if payload.publish_now:
        post = await publish_post_to_linkedin(db, post, UPLOADS_DIR)

    return post


@app.put("/api/linkedin/posts/{post_id}", response_model=LinkedInPostOut)
def update_linkedin_post(post_id: int, payload: LinkedInPostUpdate, db: Session = Depends(get_db)):
    post = db.query(LinkedInPost).filter(LinkedInPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post tidak ditemukan")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(post, k, v)
    db.commit()
    db.refresh(post)
    return post


@app.post("/api/linkedin/posts/{post_id}/publish", response_model=LinkedInPostOut)
async def publish_linkedin_post_now(post_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    post = db.query(LinkedInPost).filter(LinkedInPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post tidak ditemukan")
    return await publish_post_to_linkedin(db, post, UPLOADS_DIR)


@app.delete("/api/linkedin/posts/{post_id}")
def delete_linkedin_post(post_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    post = db.query(LinkedInPost).filter(LinkedInPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post tidak ditemukan")
    db.delete(post)
    db.commit()
    return {"deleted": True, "id": post_id}


# ==================== SETTINGS ====================
@app.get("/api/settings")
def read_settings(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return get_all_settings(db, mask_secrets=True)


@app.put("/api/settings")
def update_settings(payload: SettingsPayload, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return set_settings(db, payload.settings)


# ==================== CUSTOM AI MODEL TRAINER ====================
@app.get("/api/trainer/status")
def trainer_status(db: Session = Depends(get_db)):
    return get_custom_model_status(db)


@app.get("/api/trainer/samples", response_model=List[TrainingSampleOut])
def list_training_samples(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(TrainingSample).order_by(TrainingSample.created_at.desc()).all()


@app.post("/api/trainer/samples", response_model=TrainingSampleOut)
def create_training_sample(payload: TrainingSampleCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sample = TrainingSample(source="manual", **payload.model_dump())
    db.add(sample)
    db.commit()
    db.refresh(sample)
    return sample


@app.delete("/api/trainer/samples/{sample_id}")
def delete_training_sample(sample_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    s = db.query(TrainingSample).filter(TrainingSample.id == sample_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sampel training tidak ditemukan")
    db.delete(s)
    db.commit()
    return {"deleted": True, "id": sample_id}


@app.post("/api/trainer/import-portfolio")
def trainer_import_portfolio(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    added = import_samples_from_portfolio(db)
    return {"imported": added, "total_samples": db.query(TrainingSample).count()}


@app.post("/api/trainer/train", response_model=TrainedModelRunOut)
def trainer_train_model(payload: TrainModelRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    try:
        return train_custom_model(
            db=db,
            model_name=payload.model_name,
            include_portfolio_items=payload.include_portfolio_items,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/trainer/runs", response_model=List[TrainedModelRunOut])
def list_training_runs(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(TrainedModelRun).order_by(TrainedModelRun.created_at.desc()).all()


@app.post("/api/trainer/predict")
def trainer_predict(payload: CustomPredictRequest, _: User = Depends(get_current_user)):
    try:
        cat_info = predict_category(payload.text)
        chosen_cat = payload.category or cat_info["category"]
        if payload.task_type == "category_classify":
            return {"prediction": cat_info}
        if payload.task_type == "rebrand":
            res = generate_rebrand_with_custom_model(
                raw_title=payload.text[:80],
                raw_description=payload.text,
                category=chosen_cat,
                tech_stack=[],
                impact_metrics=None,
                language=payload.language,
            )
            return {"prediction": cat_info, "result": res}
        res = generate_post_with_custom_model(
            title=payload.text[:80],
            subtitle=None,
            description=payload.text,
            organization=None,
            role=None,
            impact_metrics=None,
            tech_stack=[],
            tags=[],
            category=chosen_cat,
            language=payload.language,
        )
        return {"prediction": cat_info, "result": res}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/trainer/export/jsonl")
def trainer_export_jsonl(db: Session = Depends(get_db)):
    return PlainTextResponse(
        content=export_jsonl_dataset(db),
        media_type="application/jsonl",
        headers={"Content-Disposition": 'attachment; filename="portopulse_dataset.jsonl"'},
    )


@app.get("/api/trainer/export/modelfile")
def trainer_export_modelfile(db: Session = Depends(get_db)):
    return PlainTextResponse(
        content=export_ollama_modelfile(db),
        media_type="text/plain",
        headers={"Content-Disposition": 'attachment; filename="Modelfile"'},
    )


@app.get("/api/trainer/export/lora-script")
def trainer_export_lora_script():
    return PlainTextResponse(
        content=export_lora_training_script(),
        media_type="text/x-python",
        headers={"Content-Disposition": 'attachment; filename="train_lora.py"'},
    )


# ==================== PRODUCTION PWA FRONTEND SERVING ====================
FRONTEND_DIST = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "dist"))
if os.path.isdir(FRONTEND_DIST):
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend_assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("uploads/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(
            os.path.join(FRONTEND_DIST, "index.html"),
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
