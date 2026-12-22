from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class EvidenceOut(BaseModel):
    id: int
    item_id: int
    filename: str
    original_name: str
    file_url: str
    file_type: str
    file_size: int
    caption: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PortfolioItemBase(BaseModel):
    category: str = Field(..., pattern="^(achievement|campus_pro|real_project|pro_activity|social_impact|other_activity)$")
    title: str = Field(..., min_length=1, max_length=255)
    raw_title: Optional[str] = None
    subtitle: Optional[str] = None
    organization: Optional[str] = None
    role: Optional[str] = None
    date_start: Optional[str] = None
    date_end: Optional[str] = None
    status: Optional[str] = "completed"
    raw_description: Optional[str] = None
    professional_description: Optional[str] = None
    impact_metrics: Optional[str] = None
    tech_stack: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    project_url: Optional[str] = None
    repo_url: Optional[str] = None
    certificate_url: Optional[str] = None
    related_project_id: Optional[int] = None
    pos_x: Optional[float] = 80.0
    pos_y: Optional[float] = 80.0
    card_color: Optional[str] = None
    is_featured: Optional[bool] = False


class PortfolioItemCreate(PortfolioItemBase):
    pass


class PortfolioItemUpdate(BaseModel):
    category: Optional[str] = None
    title: Optional[str] = None
    raw_title: Optional[str] = None
    subtitle: Optional[str] = None
    organization: Optional[str] = None
    role: Optional[str] = None
    date_start: Optional[str] = None
    date_end: Optional[str] = None
    status: Optional[str] = None
    raw_description: Optional[str] = None
    professional_description: Optional[str] = None
    impact_metrics: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    project_url: Optional[str] = None
    repo_url: Optional[str] = None
    certificate_url: Optional[str] = None
    related_project_id: Optional[int] = None
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None
    card_color: Optional[str] = None
    is_featured: Optional[bool] = None
    linkedin_status: Optional[str] = None
    linkedin_post_url: Optional[str] = None


class CanvasPositionUpdate(BaseModel):
    pos_x: float
    pos_y: float


class PortfolioItemOut(PortfolioItemBase):
    id: int
    linkedin_status: str
    linkedin_post_url: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    evidences: List[EvidenceOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class AIRebrandRequest(BaseModel):
    item_id: Optional[int] = None
    raw_title: str
    raw_description: str
    category: str = "campus_pro"
    tech_stack: List[str] = Field(default_factory=list)
    impact_metrics: Optional[str] = None
    provider: str = "auto"  # auto | ollama | gemini | template
    model: Optional[str] = None
    language: str = "id"  # id | en


class AIRebrandResponse(BaseModel):
    professional_title: str
    subtitle: str
    professional_description: str
    suggested_metrics: str
    suggested_tags: List[str]
    provider_used: str
    model_used: str


class AIGeneratePostRequest(BaseModel):
    item_id: int
    provider: str = "auto"  # auto | ollama | gemini | template
    model: Optional[str] = None
    tone: str = "professional"  # professional | storytelling | technical | founder
    language: str = "id"  # id | en
    custom_angle: Optional[str] = None


class AIGeneratePostResponse(BaseModel):
    content: str
    provider_used: str
    model_used: str


class AISmartIntakeRequest(BaseModel):
    raw_input: str = Field(..., min_length=5)
    provider: str = "auto"  # auto | custom | ollama | gemini | template
    language: str = "id"  # id | en


class AISmartIntakeResponse(BaseModel):
    category: str
    title: str
    subtitle: str
    organization: str
    role: str
    professional_description: str
    impact_metrics: str
    tech_stack: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    provider_used: str
    model_used: str


class LinkedInPostCreate(BaseModel):
    item_id: Optional[int] = None
    content: str
    ai_provider: Optional[str] = "manual"
    ai_model: Optional[str] = None
    tone: Optional[str] = "professional"
    language: Optional[str] = "id"
    visibility: Optional[str] = "PUBLIC"
    image_evidence_id: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    publish_now: bool = False


class LinkedInPostUpdate(BaseModel):
    content: Optional[str] = None
    visibility: Optional[str] = None
    image_evidence_id: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    status: Optional[str] = None


class LinkedInPostOut(BaseModel):
    id: int
    item_id: Optional[int] = None
    content: str
    ai_provider: str
    ai_model: Optional[str] = None
    tone: str
    language: str
    visibility: str
    image_evidence_id: Optional[int] = None
    status: str
    scheduled_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    linkedin_post_urn: Optional[str] = None
    linkedin_post_url: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SettingsPayload(BaseModel):
    settings: Dict[str, Any]


class TrainingSampleCreate(BaseModel):
    task_type: str = Field("linkedin_post", pattern="^(linkedin_post|rebrand|category_classify)$")
    category: str = Field("real_project", pattern="^(achievement|campus_pro|real_project|pro_activity|social_impact|other_activity)$")
    tone: str = "storytelling"
    language: str = "id"
    input_text: str = Field(..., min_length=3)
    output_text: str = Field(..., min_length=3)
    tags: List[str] = Field(default_factory=list)


class TrainingSampleOut(BaseModel):
    id: int
    task_type: str
    category: str
    tone: str
    language: str
    input_text: str
    output_text: str
    tags: List[str] = Field(default_factory=list)
    source: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TrainModelRequest(BaseModel):
    model_name: str = "PortoPulse-Personal-AI"
    include_portfolio_items: bool = True


class TrainedModelRunOut(BaseModel):
    id: int
    model_name: str
    version: str
    sample_count: int
    vocab_size: int
    category_accuracy: float
    duration_ms: int
    artifact_path: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CustomPredictRequest(BaseModel):
    text: str
    task_type: str = "linkedin_post"  # linkedin_post | rebrand | category_classify
    category: Optional[str] = None
    tone: str = "storytelling"
    language: str = "id"


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
