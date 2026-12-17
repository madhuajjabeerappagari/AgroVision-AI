"""Downloadable PDF report generator using ReportLab."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.config import settings
from backend.app.models import DetectionRecord, Disease, Treatment
from backend.app.services.confidence import assess_prediction_confidence


def generate_detection_pdf(
    record: DetectionRecord,
    disease: Optional[Disease],
    treatment: Optional[Treatment],
) -> bytes:
    """Build a structured PDF disease detection & advisory report in memory."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        title=f"AgroVision AI Report #{record.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AgroTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#14532D"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "AgroH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#166534"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "AgroBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1F2937"),
    )
    warn_style = ParagraphStyle(
        "AgroWarn",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=12,
        backColor=colors.HexColor("#FEF9C3"),
        borderColor=colors.HexColor("#CA8A04"),
        borderPadding=6,
        textColor=colors.HexColor("#713F12"),
    )

    elements = []
    elements.append(Paragraph("AgroVision AI — Plant Disease Detection & Advisory Report", title_style))
    elements.append(
        Paragraph(
            f"Report ID: #{record.id} | Timestamp: {record.created_at.strftime('%Y-%m-%d %H:%M UTC')} | "
            f"Model: {record.model_version}",
            body_style,
        )
    )
    elements.append(Spacer(1, 10))

    conf_info = assess_prediction_confidence(record.confidence)
    conf_display = (
        f"{conf_info['confidence']:.2f}%"
        if conf_info["confidence"] is not None
        else "Unavailable"
    )
    status_label = "HEALTHY" if record.is_healthy else "INFECTED / DISEASED"
    if conf_info["is_low_confidence"]:
        status_label = f"UNCONFIRMED ({status_label})"

    summary_data = [
        ["Predicted Crop", record.predicted_crop, "Selected Crop", record.crop_selected],
        ["Top Candidate", record.predicted_disease, "Diagnosis Status", status_label],
        ["AI Model Confidence", conf_display, "Visual Leaf Severity", f"{record.severity_level} ({record.severity_score:.1f}%)"],
    ]
    summary_table = Table(summary_data, colWidths=[1.3 * inch, 2.2 * inch, 1.3 * inch, 2.2 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#DCFCE7")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#DCFCE7")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BBF7D0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            f"<b>Confidence Notice (Threshold {conf_info['confidence_threshold']:.0f}%):</b> "
            f"{conf_info['confidence_notice']}",
            warn_style if conf_info["is_low_confidence"] else body_style,
        )
    )
    elements.append(Spacer(1, 8))

    # Images side-by-side if present on disk
    img_path = settings.upload_dir_resolved / record.image_filename
    cam_path = settings.gradcam_dir_resolved / record.gradcam_filename if record.gradcam_filename else None
    img_cells = []
    img_captions = []
    if img_path.exists():
        img_cells.append(RLImage(str(img_path), width=2.4 * inch, height=2.4 * inch))
        img_captions.append("Uploaded Leaf Photograph")
    if cam_path and cam_path.exists():
        img_cells.append(RLImage(str(cam_path), width=2.4 * inch, height=2.4 * inch))
        img_captions.append("Grad-CAM Attention Heatmap")
    if img_cells:
        img_table = Table([img_cells, img_captions], colWidths=[3.3 * inch] * len(img_cells))
        img_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTSIZE", (0, 1), (-1, 1), 8.5),
                    ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#374151")),
                ]
            )
        )
        elements.append(img_table)
        elements.append(Spacer(1, 8))

    # Top-3 predictions
    try:
        top_preds = json.loads(record.top_predictions_json)
    except Exception:
        top_preds = []
    if top_preds:
        elements.append(Paragraph("Top-3 AI Predictions", h2_style))
        for i, p in enumerate(top_preds, start=1):
            elements.append(
                Paragraph(
                    f"{i}. {p.get('crop_name')} — {p.get('disease_name')}: {p.get('confidence', 0):.2f}%",
                    body_style,
                )
            )

    elements.append(Paragraph("Severity Estimation & Limitations", h2_style))
    elements.append(Paragraph(record.severity_explanation, body_style))

    if disease:
        elements.append(Paragraph("Disease Profile & Agronomic Explanation", h2_style))
        elements.append(Paragraph(f"<b>Pathogen:</b> {disease.pathogen_scientific_name} ({disease.pathogen_type})", body_style))
        elements.append(Paragraph(f"<b>Affected Plant Parts:</b> {disease.affected_parts}", body_style))
        elements.append(Paragraph(f"<b>Description:</b> {disease.description}", body_style))
        elements.append(Paragraph(f"<b>Visual Symptoms:</b> {disease.visual_symptoms}", body_style))
        elements.append(Paragraph(f"<b>Causes & Transmission:</b> {disease.causes_and_transmission}", body_style))
        elements.append(Paragraph(f"<b>Favorable Conditions:</b> {disease.favorable_conditions}", body_style))
        elements.append(Paragraph(f"<b>Cultural & Preventive Measures:</b> {disease.cultural_management} {disease.prevention_tips}", body_style))

    if treatment:
        elements.append(Paragraph("Treatment & Safety Recommendations", h2_style))
        elements.append(Paragraph(f"<b>Non-Chemical Management:</b> {treatment.non_chemical_management}", body_style))
        elements.append(Paragraph(f"<b>Organic Options:</b> {treatment.organic_options}", body_style))
        elements.append(Paragraph(f"<b>Biological Control:</b> {treatment.biological_control}", body_style))
        elements.append(Paragraph(f"<b>Active Ingredients (Reference):</b> {treatment.active_ingredients}", body_style))
        elements.append(Paragraph(f"<b>Verified Product Examples:</b> {treatment.verified_product_examples}", body_style))
        elements.append(Paragraph(f"<b>Safety Precautions:</b> {treatment.safety_precautions}", body_style))
        elements.append(Paragraph(f"<b>PHI / REI:</b> PHI: {treatment.phi_interval} | REI: {treatment.rei_interval}", body_style))
        elements.append(Paragraph(f"<b>Source:</b> {treatment.source_name} ({treatment.source_url})", body_style))

    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "<b>PRELIMINARY AI ADVISORY DISCLAIMER:</b> AgroVision AI predictions and visual severity "
            "estimates are preliminary decision-support outputs. Always confirm the diagnosis with a "
            "qualified agronomist or local agricultural extension office, and read the official registered "
            "product label before applying any chemical pesticide or fungicide.",
            warn_style,
        )
    )

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
