"""User dashboard statistics, detection history, and PDF report download endpoints."""

from __future__ import annotations

from collections import defaultdict
import csv
import io
from typing import Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from PIL import Image
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models import DetectionRecord, Disease, Treatment
from backend.app.routers.helpers import serialize_detection, serialize_disease
from backend.app.services.pdf_report import generate_detection_pdf
from ml.config import IMAGE_SIZE
from ml.gradcam import estimate_visual_severity

router = APIRouter(prefix="/api", tags=["Dashboard & History"])


@router.get("/dashboard/stats")
def get_dashboard_stats(
    user_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Aggregate scan counts, healthy/infected ratios, recent detections, and crop-wise statistics."""
    query = db.query(DetectionRecord)
    if user_id is not None:
        query = query.filter(DetectionRecord.user_id == user_id)

    records = query.order_by(DetectionRecord.created_at.desc()).all()
    total_scans = len(records)
    healthy_plants = sum(1 for r in records if r.is_healthy)
    infected_plants = total_scans - healthy_plants

    crop_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"healthy": 0, "infected": 0, "total": 0})
    disease_counts: dict[str, int] = defaultdict(int)

    for r in records:
        crop_buckets[r.predicted_crop]["total"] += 1
        if r.is_healthy:
            crop_buckets[r.predicted_crop]["healthy"] += 1
        else:
            crop_buckets[r.predicted_crop]["infected"] += 1
            disease_counts[r.predicted_disease] += 1

    crop_wise_stats = [
        {"crop": crop, **counts}
        for crop, counts in sorted(crop_buckets.items(), key=lambda x: x[1]["total"], reverse=True)
    ]
    disease_distribution = [
        {"disease": name, "count": count}
        for name, count in sorted(disease_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    recently_detected = [serialize_detection(r) for r in records[:6]]

    return {
        "total_scans": total_scans,
        "healthy_plants": healthy_plants,
        "infected_plants": infected_plants,
        "recently_detected": recently_detected,
        "crop_wise_stats": crop_wise_stats,
        "disease_distribution": disease_distribution,
    }


@router.get("/history")
def list_detection_history(
    q: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None, description="healthy or infected"),
    severity: Optional[str] = Query(default=None, description="Low, Medium, or High"),
    review_status: Optional[str] = Query(default=None, description="pending, verified, or flagged"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """List saved plant disease detection history with search and filters."""
    query = db.query(DetectionRecord)
    if crop and crop.lower() != "all":
        query = query.filter(DetectionRecord.predicted_crop.ilike(f"%{crop}%"))
    if status and status.lower() == "healthy":
        query = query.filter(DetectionRecord.is_healthy == True)  # noqa: E712
    elif status and status.lower() == "infected":
        query = query.filter(DetectionRecord.is_healthy == False)  # noqa: E712
    if severity and severity.lower() != "all":
        query = query.filter(DetectionRecord.severity_level.ilike(severity))
    if review_status and review_status.lower() != "all":
        query = query.filter(DetectionRecord.review_status == review_status)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                DetectionRecord.predicted_crop.ilike(pattern),
                DetectionRecord.predicted_disease.ilike(pattern),
                DetectionRecord.notes.ilike(pattern),
            )
        )
    records = query.order_by(DetectionRecord.created_at.desc()).limit(limit).all()
    return [serialize_detection(r) for r in records]


@router.get("/history/export/csv")
def export_history_csv(db: Session = Depends(get_db)):
    """Export all detection records as downloadable CSV."""
    records = db.query(DetectionRecord).order_by(DetectionRecord.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Timestamp",
            "Crop Selected",
            "Predicted Crop",
            "Predicted Disease",
            "Healthy",
            "Confidence (%)",
            "Severity Level",
            "Severity Score (%)",
            "Review Status",
            "Notes",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r.id,
                r.created_at.isoformat() if r.created_at else "",
                r.crop_selected,
                r.predicted_crop,
                r.predicted_disease,
                "Healthy" if r.is_healthy else "Infected",
                round(r.confidence, 2),
                r.severity_level,
                round(r.severity_score, 2),
                r.review_status,
                r.notes,
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="AgroVision_Prediction_History.csv"'},
    )


@router.get("/history/{record_id}")
def get_detection_detail(record_id: int, db: Session = Depends(get_db)):
    """Fetch a single detection record enriched with severity breakdown, disease, and treatment info."""
    record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Detection record not found.")

    disease = (
        db.query(Disease)
        .filter(Disease.plantvillage_label == record.plantvillage_label)
        .first()
    )
    treatment = (
        db.query(Treatment).filter(Treatment.disease_id == disease.id).first()
        if disease
        else None
    )

    severity_breakdown = None
    img_path = settings.upload_dir_resolved / record.image_filename
    if img_path.exists():
        try:
            with Image.open(img_path) as im:
                rgb = np.array(im.convert("RGB").resize(IMAGE_SIZE), dtype=np.uint8)
            heatmap_zero = np.ones((7, 7), dtype=np.float32) * (record.severity_score / 100.0)
            severity_breakdown = estimate_visual_severity(rgb, heatmap_zero, record.is_healthy)
            severity_breakdown["severity_level"] = record.severity_level
            severity_breakdown["severity_score"] = record.severity_score
        except Exception:
            severity_breakdown = None

    return {
        "record": serialize_detection(record),
        "severity_breakdown": severity_breakdown,
        "disease_info": serialize_disease(disease) if disease else None,
        "treatment_info": treatment,
    }


@router.get("/history/{record_id}/pdf")
def download_detection_pdf(record_id: int, db: Session = Depends(get_db)):
    """Generate and stream a downloadable PDF diagnostic report."""
    record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Detection record not found.")

    disease = (
        db.query(Disease)
        .filter(Disease.plantvillage_label == record.plantvillage_label)
        .first()
    )
    treatment = (
        db.query(Treatment).filter(Treatment.disease_id == disease.id).first()
        if disease
        else None
    )
    pdf_bytes = generate_detection_pdf(record, disease, treatment)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="AgroVision_Report_{record.id}.pdf"'
        },
    )


@router.delete("/history/{record_id}")
def delete_detection_record(record_id: int, db: Session = Depends(get_db)):
    """Delete a detection record."""
    record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Detection record not found.")
    db.delete(record)
    db.commit()
    return {"deleted": True, "id": record_id}
