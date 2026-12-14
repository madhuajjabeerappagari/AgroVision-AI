"""Pydantic schemas for request validation and API responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CropBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    scientific_name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(..., min_length=1, max_length=60)
    optimal_temp_min: float
    optimal_temp_max: float
    optimal_humidity_min: float
    optimal_humidity_max: float
    optimal_ph_min: float = 5.5
    optimal_ph_max: float = 7.0
    soil_types: str
    growing_season: str
    description: str


class CropCreate(CropBase):
    pass


class CropUpdate(BaseModel):
    name: Optional[str] = None
    scientific_name: Optional[str] = None
    category: Optional[str] = None
    optimal_temp_min: Optional[float] = None
    optimal_temp_max: Optional[float] = None
    optimal_humidity_min: Optional[float] = None
    optimal_humidity_max: Optional[float] = None
    optimal_ph_min: Optional[float] = None
    optimal_ph_max: Optional[float] = None
    soil_types: Optional[str] = None
    growing_season: Optional[str] = None
    description: Optional[str] = None


class CropOut(CropBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class TreatmentBase(BaseModel):
    disease_id: int
    crop_name: str
    non_chemical_management: str
    organic_options: str
    biological_control: str
    active_ingredients: str
    verified_product_examples: str
    registration_and_label_notes: str
    application_restrictions: str
    safety_precautions: str
    phi_interval: str
    rei_interval: str
    source_name: str
    source_url: str
    is_verified: bool = True


class TreatmentCreate(TreatmentBase):
    pass


class TreatmentUpdate(BaseModel):
    non_chemical_management: Optional[str] = None
    organic_options: Optional[str] = None
    biological_control: Optional[str] = None
    active_ingredients: Optional[str] = None
    verified_product_examples: Optional[str] = None
    registration_and_label_notes: Optional[str] = None
    application_restrictions: Optional[str] = None
    safety_precautions: Optional[str] = None
    phi_interval: Optional[str] = None
    rei_interval: Optional[str] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    is_verified: Optional[bool] = None


class TreatmentOut(TreatmentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class DiseaseBase(BaseModel):
    crop_id: int
    plantvillage_label: str
    name: str
    pathogen_scientific_name: str
    pathogen_type: str
    is_healthy: bool = False
    description: str
    visual_symptoms: str
    early_symptoms: str
    advanced_symptoms: str
    causes_and_transmission: str
    favorable_conditions: str
    affected_parts: str
    severity_levels_guide: str
    organic_management: str
    cultural_management: str
    biological_control: str
    chemical_control_info: str
    prevention_tips: str
    favorable_temp_min: float = 15.0
    favorable_temp_max: float = 30.0
    favorable_humidity_min: float = 70.0
    source_reference: str


class DiseaseCreate(DiseaseBase):
    pass


class DiseaseUpdate(BaseModel):
    name: Optional[str] = None
    pathogen_scientific_name: Optional[str] = None
    pathogen_type: Optional[str] = None
    description: Optional[str] = None
    visual_symptoms: Optional[str] = None
    early_symptoms: Optional[str] = None
    advanced_symptoms: Optional[str] = None
    causes_and_transmission: Optional[str] = None
    favorable_conditions: Optional[str] = None
    affected_parts: Optional[str] = None
    severity_levels_guide: Optional[str] = None
    organic_management: Optional[str] = None
    cultural_management: Optional[str] = None
    biological_control: Optional[str] = None
    chemical_control_info: Optional[str] = None
    prevention_tips: Optional[str] = None
    favorable_temp_min: Optional[float] = None
    favorable_temp_max: Optional[float] = None
    favorable_humidity_min: Optional[float] = None
    source_reference: Optional[str] = None


class DiseaseOut(DiseaseBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    crop_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    name: str
    email: str
    role: str = "farmer"
    preferred_language: str = "en"
    location: str = ""


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    preferred_language: Optional[str] = None
    location: Optional[str] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str
    preferred_language: str
    location: str
    is_active: bool
    created_at: datetime


class TopPrediction(BaseModel):
    plantvillage_label: str
    crop_name: str
    disease_name: str
    is_healthy: bool
    confidence: float


class DetectionRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: Optional[int]
    crop_selected: str
    predicted_crop: str
    predicted_disease: str
    plantvillage_label: str
    is_healthy: bool
    confidence: float
    top_predictions: List[TopPrediction] = []
    severity_level: str
    severity_score: float
    severity_explanation: str
    image_url: str
    gradcam_url: str
    model_version: str
    notes: str
    review_status: str
    created_at: datetime


class DetectionReviewUpdate(BaseModel):
    review_status: str = Field(..., pattern="^(pending|verified|flagged)$")
    notes: Optional[str] = None


class AssistantChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    language: str = Field(default="en", pattern="^(en|te|hi)$")
    disease_context: Optional[str] = None


class WeatherAlertRequest(BaseModel):
    crop_name: Optional[str] = None
    temperature_c: float = Field(..., ge=-20, le=60)
    humidity_percent: float = Field(..., ge=0, le=100)
    rainfall_mm: float = Field(default=0.0, ge=0, le=500)
    leaf_wetness_hours: float = Field(default=4.0, ge=0, le=24)


class CropRecommendRequest(BaseModel):
    temperature_c: float = Field(..., ge=-10, le=55)
    humidity_percent: float = Field(..., ge=0, le=100)
    soil_ph: float = Field(default=6.5, ge=3.5, le=9.5)
    soil_type: str = Field(default="loamy")
    season: Optional[str] = None


class DashboardStatsOut(BaseModel):
    total_scans: int
    healthy_plants: int
    infected_plants: int
    recently_detected: List[Dict[str, Any]]
    crop_wise_stats: List[Dict[str, Any]]
    disease_distribution: List[Dict[str, Any]]
