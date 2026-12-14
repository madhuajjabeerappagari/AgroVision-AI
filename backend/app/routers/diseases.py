"""Crops and Disease Encyclopedia endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Crop, Disease
from backend.app.routers.helpers import serialize_disease
from backend.app.schemas import CropOut

router = APIRouter(prefix="/api", tags=["Encyclopedia"])


@router.get("/crops", response_model=list[CropOut])
def list_crops(db: Session = Depends(get_db)):
    """Return all supported agricultural crops."""
    return db.query(Crop).order_by(Crop.name.asc()).all()


@router.get("/diseases")
def list_diseases(
    q: Optional[str] = Query(default=None, description="Search keyword"),
    crop: Optional[str] = Query(default=None, description="Filter by crop name"),
    pathogen_type: Optional[str] = Query(default=None, description="Filter by pathogen type"),
    include_healthy: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Search and filter the verified Disease Encyclopedia."""
    query = db.query(Disease).join(Crop)

    if not include_healthy:
        query = query.filter(Disease.is_healthy == False)  # noqa: E712

    if crop and crop.lower() != "all":
        query = query.filter(Crop.name.ilike(f"%{crop}%"))

    if pathogen_type and pathogen_type.lower() != "all":
        query = query.filter(Disease.pathogen_type.ilike(f"%{pathogen_type}%"))

    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Disease.name.ilike(pattern),
                Disease.pathogen_scientific_name.ilike(pattern),
                Disease.description.ilike(pattern),
                Disease.visual_symptoms.ilike(pattern),
                Crop.name.ilike(pattern),
            )
        )

    diseases = query.order_by(Crop.name.asc(), Disease.name.asc()).all()
    return [serialize_disease(d) for d in diseases]


@router.get("/diseases/{disease_id}")
def get_disease_detail(disease_id: int, db: Session = Depends(get_db)):
    """Get complete encyclopedia details for a single disease."""
    disease = db.query(Disease).filter(Disease.id == disease_id).first()
    if not disease:
        raise HTTPException(status_code=404, detail="Disease not found.")
    return serialize_disease(disease)
