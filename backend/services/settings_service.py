import os
from typing import Dict, Any
from sqlalchemy.orm import Session
from models import AppSetting

DEFAULT_SETTINGS: Dict[str, str] = {
    "profile_name": "Nama Anda",
    "profile_headline": "Full-Stack Engineer & AI Builder | Turning Ideas into Production Impact",
    "profile_bio": "Membangun produk digital, sistem AI, dan solusi software berdampak nyata dari kampus hingga skala startup & enterprise.",
    "profile_email": "",
    "profile_linkedin_url": "",
    "profile_github_url": "",
    "profile_location": "Indonesia",
    "ollama_base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "ollama_model": os.getenv("OLLAMA_MODEL", "llama3.2"),
    "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
    "gemini_model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    "default_ai_provider": "auto",
    "linkedin_client_id": os.getenv("LINKEDIN_CLIENT_ID", ""),
    "linkedin_client_secret": os.getenv("LINKEDIN_CLIENT_SECRET", ""),
    "linkedin_redirect_uri": os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8000/api/linkedin/callback"),
    "linkedin_access_token": os.getenv("LINKEDIN_ACCESS_TOKEN", ""),
    "linkedin_person_urn": os.getenv("LINKEDIN_PERSON_URN", ""),
    "linkedin_profile_name": "",
}

SENSITIVE_KEYS = {"gemini_api_key", "linkedin_client_secret", "linkedin_access_token"}


def get_all_settings(db: Session, mask_secrets: bool = False) -> Dict[str, Any]:
    rows = db.query(AppSetting).all()
    stored = {r.key: (r.value or "") for r in rows}
    merged: Dict[str, Any] = {}
    for k, default_val in DEFAULT_SETTINGS.items():
        val = stored.get(k, default_val)
        if mask_secrets and k in SENSITIVE_KEYS and val:
            merged[k] = val[:4] + "..." + val[-4:] if len(val) > 10 else "********"
            merged[f"{k}_configured"] = True
        else:
            merged[k] = val
            if k in SENSITIVE_KEYS:
                merged[f"{k}_configured"] = bool(val)
    return merged


def get_setting(db: Session, key: str) -> str:
    row = db.query(AppSetting).filter(AppSetting.key == key).first()
    if row and row.value is not None:
        return row.value
    return DEFAULT_SETTINGS.get(key, "")


def set_settings(db: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
    for key, value in updates.items():
        if key not in DEFAULT_SETTINGS:
            continue
        str_val = "" if value is None else str(value).strip()
        # If UI sent back masked placeholder, skip overwriting secret
        if key in SENSITIVE_KEYS and ("..." in str_val or str_val == "********"):
            continue
        row = db.query(AppSetting).filter(AppSetting.key == key).first()
        if row:
            row.value = str_val
        else:
            db.add(AppSetting(key=key, value=str_val))
    db.commit()
    return get_all_settings(db, mask_secrets=True)
