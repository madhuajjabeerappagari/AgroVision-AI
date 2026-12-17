"""SQLAlchemy ORM models for AgroVision AI."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(32), default="farmer", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    location: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    detections: Mapped[list["DetectionRecord"]] = relationship(back_populates="user")


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    scientific_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    optimal_temp_min: Mapped[float] = mapped_column(Float, nullable=False)
    optimal_temp_max: Mapped[float] = mapped_column(Float, nullable=False)
    optimal_humidity_min: Mapped[float] = mapped_column(Float, nullable=False)
    optimal_humidity_max: Mapped[float] = mapped_column(Float, nullable=False)
    optimal_ph_min: Mapped[float] = mapped_column(Float, default=5.5, nullable=False)
    optimal_ph_max: Mapped[float] = mapped_column(Float, default=7.0, nullable=False)
    soil_types: Mapped[str] = mapped_column(Text, nullable=False)
    growing_season: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    diseases: Mapped[list["Disease"]] = relationship(
        back_populates="crop", cascade="all, delete-orphan"
    )


class Disease(Base):
    __tablename__ = "diseases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    plantvillage_label: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    pathogen_scientific_name: Mapped[str] = mapped_column(String(180), nullable=False)
    pathogen_type: Mapped[str] = mapped_column(String(60), nullable=False)
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    visual_symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    early_symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    advanced_symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    causes_and_transmission: Mapped[str] = mapped_column(Text, nullable=False)
    favorable_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    affected_parts: Mapped[str] = mapped_column(String(255), nullable=False)
    severity_levels_guide: Mapped[str] = mapped_column(Text, nullable=False)
    organic_management: Mapped[str] = mapped_column(Text, nullable=False)
    cultural_management: Mapped[str] = mapped_column(Text, nullable=False)
    biological_control: Mapped[str] = mapped_column(Text, nullable=False)
    chemical_control_info: Mapped[str] = mapped_column(Text, nullable=False)
    prevention_tips: Mapped[str] = mapped_column(Text, nullable=False)
    favorable_temp_min: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)
    favorable_temp_max: Mapped[float] = mapped_column(Float, default=30.0, nullable=False)
    favorable_humidity_min: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    crop: Mapped["Crop"] = relationship(back_populates="diseases")
    treatments: Mapped[list["Treatment"]] = relationship(
        back_populates="disease", cascade="all, delete-orphan"
    )


class Treatment(Base):
    __tablename__ = "treatments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    disease_id: Mapped[int] = mapped_column(
        ForeignKey("diseases.id", ondelete="CASCADE"), nullable=False
    )
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False)
    non_chemical_management: Mapped[str] = mapped_column(Text, nullable=False)
    organic_options: Mapped[str] = mapped_column(Text, nullable=False)
    biological_control: Mapped[str] = mapped_column(Text, nullable=False)
    active_ingredients: Mapped[str] = mapped_column(Text, nullable=False)
    verified_product_examples: Mapped[str] = mapped_column(Text, nullable=False)
    registration_and_label_notes: Mapped[str] = mapped_column(Text, nullable=False)
    application_restrictions: Mapped[str] = mapped_column(Text, nullable=False)
    safety_precautions: Mapped[str] = mapped_column(Text, nullable=False)
    phi_interval: Mapped[str] = mapped_column(String(180), nullable=False)
    rei_interval: Mapped[str] = mapped_column(String(180), nullable=False)
    source_name: Mapped[str] = mapped_column(String(180), nullable=False)
    source_url: Mapped[str] = mapped_column(String(255), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    disease: Mapped["Disease"] = relationship(back_populates="treatments")


class DetectionRecord(Base):
    __tablename__ = "detection_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    crop_selected: Mapped[str] = mapped_column(String(100), default="Auto-Detect", nullable=False)
    predicted_crop: Mapped[str] = mapped_column(String(100), nullable=False)
    predicted_disease: Mapped[str] = mapped_column(String(160), nullable=False)
    plantvillage_label: Mapped[str] = mapped_column(String(160), nullable=False)
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    top_predictions_json: Mapped[str] = mapped_column(Text, nullable=False)
    severity_level: Mapped[str] = mapped_column(String(24), nullable=False)
    severity_score: Mapped[float] = mapped_column(Float, nullable=False)
    severity_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    image_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    gradcam_filename: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User | None"] = relationship(back_populates="detections")
