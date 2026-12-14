"""Treatment recommendation endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Disease, Treatment

router = APIRouter(prefix="/api", tags=["Treatments"])


@router.get("/treatments")
def list_treatments(
    crop: Optional[str] = Query(default=None),
    disease_label: Optional[str] = Query(default=None),
    disease_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return verified treatment recommendations filtered by crop or disease."""
    query = db.query(Treatment).join(Disease)

    if crop and crop.lower() != "all":
        query = query.filter(Treatment.crop_name.ilike(f"%{crop}%"))
    if disease_label:
        query = query.filter(Disease.plantvillage_label == disease_label)
    if disease_id is not None:
        query = query.filter(Treatment.disease_id == disease_id)

    items = query.order_by(Treatment.crop_name.asc()).all()
    results = []
    for t in items:
        results.append(
            {
                "id": t.id,
                "disease_id": t.disease_id,
                "disease_name": t.disease.name if t.disease else None,
                "plantvillage_label": t.disease.plantvillage_label if t.disease else None,
                "pathogen_type": t.disease.pathogen_type if t.disease else None,
                "is_healthy": t.disease.is_healthy if t.disease else False,
                "crop_name": t.crop_name,
                "non_chemical_management": t.non_chemical_management,
                "organic_options": t.organic_options,
                "biological_control": t.biological_control,
                "active_ingredients": t.active_ingredients,
                "verified_product_examples": t.verified_product_examples,
                "registration_and_label_notes": t.registration_and_label_notes,
                "application_restrictions": t.application_restrictions,
                "safety_precautions": t.safety_precautions,
                "phi_interval": t.phi_interval,
                "rei_interval": t.rei_interval,
                "source_name": t.source_name,
                "source_url": t.source_url,
                "is_verified": t.is_verified,
                "created_at": t.created_at,
            }
        )
    return results


@router.get("/treatments/{treatment_id}")
def get_treatment_detail(treatment_id: int, db: Session = Depends(get_db)):
    """Fetch a single treatment record by ID."""
    t = db.query(Treatment).filter(Treatment.id == treatment_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Treatment record not found.")
    return t
