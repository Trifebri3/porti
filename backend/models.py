from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="owner")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class PortfolioItem(Base):
    __tablename__ = "portfolio_items"

    id = Column(Integer, primary_key=True, index=True)
    # Categories: achievement | campus_pro | real_project | pro_activity
    category = Column(String(50), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    # Original campus/raw title before professional rebranding
    raw_title = Column(String(255), nullable=True)
    subtitle = Column(String(255), nullable=True)
    organization = Column(String(255), nullable=True)
    role = Column(String(255), nullable=True)
    date_start = Column(String(50), nullable=True)
    date_end = Column(String(50), nullable=True)
    status = Column(String(50), default="completed")  # draft | in_progress | completed | featured

    # Content
    raw_description = Column(Text, nullable=True)
    professional_description = Column(Text, nullable=True)
    impact_metrics = Column(String(500), nullable=True)
    tech_stack = Column(JSON, default=list)  # list of strings
    tags = Column(JSON, default=list)  # list of strings

    # Links
    project_url = Column(String(500), nullable=True)
    repo_url = Column(String(500), nullable=True)
    certificate_url = Column(String(500), nullable=True)

    # Relationship for Pillar 4 (pro_activity) -> Pillar 3 (real_project)
    related_project_id = Column(Integer, ForeignKey("portfolio_items.id", ondelete="SET NULL"), nullable=True)

    # Interactive Canvas coordinates
    pos_x = Column(Float, default=80.0)
    pos_y = Column(Float, default=80.0)
    card_color = Column(String(30), nullable=True)
    is_featured = Column(Boolean, default=False)

    # LinkedIn post status cache
    linkedin_status = Column(String(50), default="not_posted")  # not_posted | draft | scheduled | posted | failed
    linkedin_post_url = Column(String(500), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    evidences = relationship("Evidence", back_populates="item", cascade="all, delete-orphan")
    posts = relationship("LinkedInPost", back_populates="item", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidences"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("portfolio_items.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_type = Column(String(100), nullable=False)  # image | pdf | doc | link
    file_size = Column(Integer, default=0)
    caption = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    item = relationship("PortfolioItem", back_populates="evidences")


class LinkedInPost(Base):
    __tablename__ = "linkedin_posts"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("portfolio_items.id", ondelete="CASCADE"), nullable=True)
    content = Column(Text, nullable=False)
    ai_provider = Column(String(50), default="manual")  # ollama | gemini | template | manual
    ai_model = Column(String(100), nullable=True)
    tone = Column(String(50), default="professional")
    language = Column(String(20), default="id")
    visibility = Column(String(30), default="PUBLIC")  # PUBLIC | CONNECTIONS
    image_evidence_id = Column(Integer, ForeignKey("evidences.id", ondelete="SET NULL"), nullable=True)

    status = Column(String(30), default="draft")  # draft | scheduled | publishing | posted | failed
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    linkedin_post_urn = Column(String(255), nullable=True)
    linkedin_post_url = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    item = relationship("PortfolioItem", back_populates="posts")


class AppSetting(Base):
    __tablename__ = "app_settings"

    key = Column(String(100), primary_key=True, index=True)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TrainingSample(Base):
    __tablename__ = "training_samples"

    id = Column(Integer, primary_key=True, index=True)
    # task_type: linkedin_post | rebrand | category_classify
    task_type = Column(String(50), nullable=False, index=True, default="linkedin_post")
    category = Column(String(50), nullable=False, default="real_project")
    tone = Column(String(50), default="storytelling")
    language = Column(String(20), default="id")
    input_text = Column(Text, nullable=False)
    output_text = Column(Text, nullable=False)
    tags = Column(JSON, default=list)
    source = Column(String(50), default="manual")  # manual | portfolio_auto | seed
    created_at = Column(DateTime(timezone=True), default=utcnow)


class TrainedModelRun(Base):
    __tablename__ = "trained_model_runs"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(120), nullable=False)
    version = Column(String(40), nullable=False)
    sample_count = Column(Integer, default=0)
    vocab_size = Column(Integer, default=0)
    category_accuracy = Column(Float, default=0.0)
    duration_ms = Column(Integer, default=0)
    artifact_path = Column(String(500), nullable=True)
    status = Column(String(30), default="ready")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
