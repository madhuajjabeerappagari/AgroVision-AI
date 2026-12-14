"""Weather-based disease risk alert and environmental crop recommendation engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.models import Crop, Disease


def evaluate_weather_disease_alerts(
    db: Session,
    temperature_c: float,
    humidity_percent: float,
    rainfall_mm: float = 0.0,
    leaf_wetness_hours: float = 4.0,
    crop_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Assess disease outbreak risk from current weather parameters against disease epidemiology thresholds."""
    query = db.query(Disease).join(Crop).filter(Disease.is_healthy == False)  # noqa: E712
    if crop_name and crop_name.lower() != "all":
        query = query.filter(Crop.name.ilike(f"%{crop_name}%"))

    diseases = query.all()
    alerts: List[Dict[str, Any]] = []

    for d in diseases:
        score = 0
        reasons: List[str] = []

        if d.favorable_temp_min <= temperature_c <= d.favorable_temp_max:
            score += 35
            reasons.append(
                f"Temperature ({temperature_c:.1f}°C) falls inside favorable range ({d.favorable_temp_min:.0f}–{d.favorable_temp_max:.0f}°C)"
            )
        elif abs(temperature_c - (d.favorable_temp_min + d.favorable_temp_max) / 2.0) <= 5.0:
            score += 15

        if humidity_percent >= d.favorable_humidity_min:
            score += 35
            reasons.append(
                f"Relative humidity ({humidity_percent:.0f}%) meets/exceeds threshold (≥{d.favorable_humidity_min:.0f}%)"
            )
        elif humidity_percent >= d.favorable_humidity_min - 10:
            score += 15

        if d.pathogen_type in ("Fungal", "Oomycete", "Bacterial"):
            if rainfall_mm >= 5.0:
                score += 15
                reasons.append(f"Rainfall ({rainfall_mm:.1f} mm) supports spore splash/dispersal")
            if leaf_wetness_hours >= 6.0:
                score += 15
                reasons.append(f"Extended leaf wetness ({leaf_wetness_hours:.1f} hrs) aids germination")
        elif d.pathogen_type in ("Pest/Mite", "Viral"):
            if humidity_percent < 55 and temperature_c >= 26:
                score += 25
                reasons.append("Hot, low-humidity weather favors mite/whitefly vector buildup")

        if score >= 75:
            risk_level = "Critical"
        elif score >= 50:
            risk_level = "High"
        elif score >= 30:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

        if score >= 30:
            alerts.append(
                {
                    "disease_id": d.id,
                    "crop_name": d.crop.name,
                    "disease_name": d.name,
                    "pathogen_type": d.pathogen_type,
                    "risk_score": min(100, score),
                    "risk_level": risk_level,
                    "reasons": reasons,
                    "preventive_action": d.prevention_tips,
                }
            )

    alerts.sort(key=lambda x: x["risk_score"], reverse=True)
    overall_risk = alerts[0]["risk_level"] if alerts else "Low"

    return {
        "overall_risk": overall_risk,
        "weather_summary": {
            "temperature_c": temperature_c,
            "humidity_percent": humidity_percent,
            "rainfall_mm": rainfall_mm,
            "leaf_wetness_hours": leaf_wetness_hours,
        },
        "alerts": alerts[:12],
    }


def recommend_crops(
    db: Session,
    temperature_c: float,
    humidity_percent: float,
    soil_ph: float = 6.5,
    soil_type: str = "loamy",
    season: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Rank supported crops by environmental suitability score."""
    crops = db.query(Crop).all()
    recommendations: List[Dict[str, Any]] = []

    for c in crops:
        score = 0
        notes: List[str] = []

        if c.optimal_temp_min <= temperature_c <= c.optimal_temp_max:
            score += 40
            notes.append(f"Ideal temperature ({c.optimal_temp_min:.0f}–{c.optimal_temp_max:.0f}°C)")
        else:
            dist = min(abs(temperature_c - c.optimal_temp_min), abs(temperature_c - c.optimal_temp_max))
            if dist <= 4:
                score += 20
                notes.append("Near-optimal temperature")

        if c.optimal_humidity_min <= humidity_percent <= c.optimal_humidity_max:
            score += 25
            notes.append(f"Ideal humidity ({c.optimal_humidity_min:.0f}–{c.optimal_humidity_max:.0f}%)")
        elif abs(humidity_percent - (c.optimal_humidity_min + c.optimal_humidity_max) / 2.0) <= 15:
            score += 12

        if c.optimal_ph_min <= soil_ph <= c.optimal_ph_max:
            score += 20
            notes.append(f"Suitable soil pH ({c.optimal_ph_min:.1f}–{c.optimal_ph_max:.1f})")
        elif abs(soil_ph - (c.optimal_ph_min + c.optimal_ph_max) / 2.0) <= 0.8:
            score += 10

        if soil_type.lower() in c.soil_types.lower():
            score += 15
            notes.append(f"Compatible with {soil_type} soil")

        if season and season.lower() in c.growing_season.lower():
            score = min(100, score + 10)
            notes.append(f"Fits {season} growing season")

        disease_watch = [d.name for d in c.diseases if not d.is_healthy][:3]
        recommendations.append(
            {
                "crop_id": c.id,
                "crop_name": c.name,
                "scientific_name": c.scientific_name,
                "category": c.category,
                "suitability_score": min(100, score),
                "fit_reasons": notes,
                "growing_season": c.growing_season,
                "soil_types": c.soil_types,
                "key_diseases_to_watch": disease_watch,
            }
        )

    recommendations.sort(key=lambda x: x["suitability_score"], reverse=True)
    return recommendations
