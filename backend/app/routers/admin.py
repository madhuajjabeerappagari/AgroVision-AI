"""Admin dashboard management endpoints for crops, diseases, treatments, users, and scan review."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Crop, DetectionRecord, Disease, Treatment, User
from backend.app.routers.helpers import serialize_detection, serialize_disease
from backend.app.schemas import (
    CropCreate,
    CropOut,
    CropUpdate,
    DetectionReviewUpdate,
    DiseaseCreate,
    DiseaseUpdate,
    TreatmentCreate,
    TreatmentUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    """Overview metrics for the Admin Dashboard."""
    total_detections = db.query(DetectionRecord).count()
    pending_reviews = (
        db.query(DetectionRecord).filter(DetectionRecord.review_status == "pending").count()
    )
    verified_reviews = (
        db.query(DetectionRecord).filter(DetectionRecord.review_status == "verified").count()
    )
    flagged_reviews = (
        db.query(DetectionRecord).filter(DetectionRecord.review_status == "flagged").count()
    )
    return {
        "total_crops": db.query(Crop).count(),
        "total_diseases": db.query(Disease).count(),
        "total_treatments": db.query(Treatment).count(),
        "total_users": db.query(User).count(),
        "total_detections": total_detections,
        "pending_reviews": pending_reviews,
        "verified_reviews": verified_reviews,
        "flagged_reviews": flagged_reviews,
    }


# --- Crop Management ---
@router.post("/crops", response_model=CropOut, status_code=201)
def create_crop(payload: CropCreate, db: Session = Depends(get_db)):
    if db.query(Crop).filter(Crop.name == payload.name).first():
        raise HTTPException(status_code=409, detail=f"Crop '{payload.name}' already exists.")
    crop = Crop(**payload.model_dump())
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return crop


@router.put("/crops/{crop_id}", response_model=CropOut)
def update_crop(crop_id: int, payload: CropUpdate, db: Session = Depends(get_db)):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(crop, k, v)
    db.commit()
    db.refresh(crop)
    return crop


@router.delete("/crops/{crop_id}")
def delete_crop(crop_id: int, db: Session = Depends(get_db)):
    crop = db.query(Crop).filter(Crop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")
    db.delete(crop)
    db.commit()
    return {"deleted": True, "id": crop_id}


# --- Disease Management ---
@router.post("/diseases", status_code=201)
def create_disease(payload: DiseaseCreate, db: Session = Depends(get_db)):
    if not db.query(Crop).filter(Crop.id == payload.crop_id).first():
        raise HTTPException(status_code=404, detail="Referenced crop_id not found.")
    if db.query(Disease).filter(Disease.plantvillage_label == payload.plantvillage_label).first():
        raise HTTPException(status_code=409, detail="Disease with this PlantVillage label already exists.")
    disease = Disease(**payload.model_dump())
    db.add(disease)
    db.commit()
    db.refresh(disease)
    return serialize_disease(disease)


@router.put("/diseases/{disease_id}")
def update_disease(disease_id: int, payload: DiseaseUpdate, db: Session = Depends(get_db)):
    disease = db.query(Disease).filter(Disease.id == disease_id).first()
    if not disease:
        raise HTTPException(status_code=404, detail="Disease not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(disease, k, v)
    db.commit()
    db.refresh(disease)
    return serialize_disease(disease)


@router.delete("/diseases/{disease_id}")
def delete_disease(disease_id: int, db: Session = Depends(get_db)):
    disease = db.query(Disease).filter(Disease.id == disease_id).first()
    if not disease:
        raise HTTPException(status_code=404, detail="Disease not found.")
    db.delete(disease)
    db.commit()
    return {"deleted": True, "id": disease_id}


# --- Treatment Management ---
@router.post("/treatments", status_code=201)
def create_treatment(payload: TreatmentCreate, db: Session = Depends(get_db)):
    if not db.query(Disease).filter(Disease.id == payload.disease_id).first():
        raise HTTPException(status_code=404, detail="Referenced disease_id not found.")
    treatment = Treatment(**payload.model_dump())
    db.add(treatment)
    db.commit()
    db.refresh(treatment)
    return treatment


@router.put("/treatments/{treatment_id}")
def update_treatment(treatment_id: int, payload: TreatmentUpdate, db: Session = Depends(get_db)):
    treatment = db.query(Treatment).filter(Treatment.id == treatment_id).first()
    if not treatment:
        raise HTTPException(status_code=404, detail="Treatment not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(treatment, k, v)
    db.commit()
    db.refresh(treatment)
    return treatment


@router.delete("/treatments/{treatment_id}")
def delete_treatment(treatment_id: int, db: Session = Depends(get_db)):
    treatment = db.query(Treatment).filter(Treatment.id == treatment_id).first()
    if not treatment:
        raise HTTPException(status_code=404, detail="Treatment not found.")
    db.delete(treatment)
    db.commit()
    return {"deleted": True, "id": treatment_id}


# --- User Management ---
@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    user = User(**payload.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    db.delete(user)
    db.commit()
    return {"deleted": True, "id": user_id}


# --- Detection Record Review ---
@router.get("/detections")
def list_all_detections(db: Session = Depends(get_db)):
    records = db.query(DetectionRecord).order_by(DetectionRecord.created_at.desc()).all()
    return [serialize_detection(r) for r in records]


@router.patch("/detections/{record_id}/review")
def review_detection_record(
    record_id: int,
    payload: DetectionReviewUpdate,
    db: Session = Depends(get_db),
):
    record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Detection record not found.")
    record.review_status = payload.review_status
    if payload.notes is not None:
        record.notes = payload.notes
    db.commit()
    db.refresh(record)
    return serialize_detection(record)
