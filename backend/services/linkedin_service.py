import os
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from urllib.parse import urlencode
import httpx
from sqlalchemy.orm import Session
from models import LinkedInPost, Evidence, PortfolioItem
from services.settings_service import get_setting, set_settings

LINKEDIN_AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LINKEDIN_USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
LINKEDIN_ASSETS_URL = "https://api.linkedin.com/v2/assets?action=registerUpload"
LINKEDIN_UGC_URL = "https://api.linkedin.com/v2/ugcPosts"


def get_linkedin_status(db: Session) -> Dict[str, Any]:
    token = get_setting(db, "linkedin_access_token")
    person_urn = get_setting(db, "linkedin_person_urn")
    client_id = get_setting(db, "linkedin_client_id")
    profile_name = get_setting(db, "linkedin_profile_name")
    connected = bool(token and person_urn)
    return {
        "connected": connected,
        "has_oauth_app": bool(client_id),
        "person_urn": person_urn,
        "profile_name": profile_name,
        "message": (
            f"Terhubung ke LinkedIn ({profile_name or person_urn})"
            if connected
            else "Belum terhubung ke LinkedIn API. Hubungkan via OAuth atau masukkan Access Token di Pengaturan."
        ),
    }


def build_oauth_url(db: Session, state: str = "portopulse_state") -> str:
    client_id = get_setting(db, "linkedin_client_id")
    redirect_uri = get_setting(db, "linkedin_redirect_uri") or "http://localhost:8000/api/linkedin/callback"
    if not client_id:
        raise ValueError("LINKEDIN_CLIENT_ID belum diisi di Pengaturan.")
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "state": state,
        "scope": "openid profile email w_member_social",
    }
    return f"{LINKEDIN_AUTH_URL}?{urlencode(params)}"


async def exchange_code_for_token(db: Session, code: str) -> Dict[str, Any]:
    client_id = get_setting(db, "linkedin_client_id")
    client_secret = get_setting(db, "linkedin_client_secret")
    redirect_uri = get_setting(db, "linkedin_redirect_uri") or "http://localhost:8000/api/linkedin/callback"
    if not client_id or not client_secret:
        raise ValueError("Client ID dan Client Secret LinkedIn harus diisi.")

    async with httpx.AsyncClient(timeout=30.0) as client:
        token_resp = await client.post(
            LINKEDIN_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": client_id,
                "client_secret": client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        access_token = token_data.get("access_token", "")
        if not access_token:
            raise RuntimeError("Access token tidak ditemukan pada respons LinkedIn.")

        # Fetch member sub (URN) via OpenID userinfo
        user_resp = await client.get(
            LINKEDIN_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        person_urn = ""
        profile_name = ""
        if user_resp.status_code == 200:
            u = user_resp.json()
            sub = u.get("sub", "")
            if sub:
                person_urn = sub if sub.startswith("urn:li:person:") else f"urn:li:person:{sub}"
            profile_name = u.get("name", "")

        set_settings(
            db,
            {
                "linkedin_access_token": access_token,
                "linkedin_person_urn": person_urn,
                "linkedin_profile_name": profile_name,
            },
        )
        return {"connected": True, "person_urn": person_urn, "profile_name": profile_name}


async def _upload_image_to_linkedin(
    client: httpx.AsyncClient,
    access_token: str,
    person_urn: str,
    file_path: str,
) -> Optional[str]:
    if not os.path.exists(file_path):
        return None
    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": person_urn,
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
        }
    }
    reg_resp = await client.post(
        LINKEDIN_ASSETS_URL,
        json=register_payload,
        headers={
            "Authorization": f"Bearer {access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json",
        },
    )
    reg_resp.raise_for_status()
    reg_data = reg_resp.json()
    asset_urn = reg_data.get("value", {}).get("asset")
    upload_url = (
        reg_data.get("value", {})
        .get("uploadMechanism", {})
        .get("com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {})
        .get("uploadUrl")
    )
    if not asset_urn or not upload_url:
        return None

    with open(file_path, "rb") as f:
        img_bytes = f.read()

    up_resp = await client.put(
        upload_url,
        content=img_bytes,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/octet-stream",
        },
    )
    up_resp.raise_for_status()
    return asset_urn


async def publish_post_to_linkedin(db: Session, post: LinkedInPost, uploads_dir: str) -> LinkedInPost:
    access_token = get_setting(db, "linkedin_access_token")
    person_urn = get_setting(db, "linkedin_person_urn")

    if not access_token or not person_urn:
        post.status = "failed"
        post.error_message = (
            "LinkedIn belum terhubung (Access Token / Person URN kosong). "
            "Buka tab Pengaturan untuk menghubungkan LinkedIn API, atau gunakan tombol Copy & Buka LinkedIn."
        )
        if post.item_id:
            item = db.query(PortfolioItem).filter(PortfolioItem.id == post.item_id).first()
            if item:
                item.linkedin_status = "failed"
        db.commit()
        db.refresh(post)
        return post

    if not person_urn.startswith("urn:li:person:"):
        person_urn = f"urn:li:person:{person_urn}"

    post.status = "publishing"
    post.error_message = None
    db.commit()

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            asset_urn = None
            if post.image_evidence_id:
                ev = db.query(Evidence).filter(Evidence.id == post.image_evidence_id).first()
                if ev and ev.file_type == "image":
                    file_path = os.path.join(uploads_dir, ev.filename)
                    asset_urn = await _upload_image_to_linkedin(client, access_token, person_urn, file_path)

            share_content: Dict[str, Any] = {
                "shareCommentary": {"text": post.content},
                "shareMediaCategory": "IMAGE" if asset_urn else "NONE",
            }
            if asset_urn:
                share_content["media"] = [
                    {
                        "status": "READY",
                        "media": asset_urn,
                    }
                ]

            payload = {
                "author": person_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": share_content,
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": post.visibility or "PUBLIC",
                },
            }

            resp = await client.post(
                LINKEDIN_UGC_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "X-Restli-Protocol-Version": "2.0.0",
                    "Content-Type": "application/json",
                },
            )
            resp.raise_for_status()
            post_urn = resp.headers.get("x-restli-id") or resp.json().get("id", "")
            post_url = f"https://www.linkedin.com/feed/update/{post_urn}/" if post_urn else None

            post.status = "posted"
            post.published_at = datetime.now(timezone.utc)
            post.linkedin_post_urn = post_urn
            post.linkedin_post_url = post_url
            post.error_message = None

            if post.item_id:
                item = db.query(PortfolioItem).filter(PortfolioItem.id == post.item_id).first()
                if item:
                    item.linkedin_status = "posted"
                    if post_url:
                        item.linkedin_post_url = post_url

            db.commit()
            db.refresh(post)
            return post
    except Exception as exc:
        post.status = "failed"
        post.error_message = f"Gagal publish ke LinkedIn: {exc}"
        if post.item_id:
            item = db.query(PortfolioItem).filter(PortfolioItem.id == post.item_id).first()
            if item:
                item.linkedin_status = "failed"
        db.commit()
        db.refresh(post)
        return post
