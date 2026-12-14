"""Smart advisory endpoints: AI Agricultural Assistant, Weather Alerts, and Crop Recommendation."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas import AssistantChatRequest, CropRecommendRequest, WeatherAlertRequest
from backend.app.services.advisory_engine import evaluate_weather_disease_alerts, recommend_crops
from backend.app.services.assistant import answer_agricultural_question

router = APIRouter(prefix="/api", tags=["Smart Advisory"])


@router.post("/assistant/chat")
def assistant_chat(payload: AssistantChatRequest, db: Session = Depends(get_db)):
    """Grounded multilingual Q&A assistant backed by verified disease/treatment knowledge."""
    return answer_agricultural_question(
        db=db,
        question=payload.question,
        language=payload.language,
        disease_context=payload.disease_context,
    )


@router.post("/advisory/weather-alerts")
def weather_disease_alerts(payload: WeatherAlertRequest, db: Session = Depends(get_db)):
    """Identify favorable weather conditions for crop disease development."""
    return evaluate_weather_disease_alerts(
        db=db,
        temperature_c=payload.temperature_c,
        humidity_percent=payload.humidity_percent,
        rainfall_mm=payload.rainfall_mm,
        leaf_wetness_hours=payload.leaf_wetness_hours,
        crop_name=payload.crop_name,
    )


@router.post("/advisory/crop-recommend")
def crop_recommendation(payload: CropRecommendRequest, db: Session = Depends(get_db)):
    """Recommend suitable crops based on temperature, humidity, soil pH, soil type, and season."""
    return {
        "input": payload.model_dump(),
        "recommendations": recommend_crops(
            db=db,
            temperature_c=payload.temperature_c,
            humidity_percent=payload.humidity_percent,
            soil_ph=payload.soil_ph,
            soil_type=payload.soil_type,
            season=payload.season,
        ),
    }
