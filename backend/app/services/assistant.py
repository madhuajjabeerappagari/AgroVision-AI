"""Grounded AI Agricultural Assistant backed by the verified SQLite/MySQL knowledge base."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.models import Crop, Disease, Treatment

LANG_HEADERS = {
    "en": {
        "disclaimer": "Preliminary Advisory: Confirm diagnosis locally and follow official registered product labels before applying any chemical treatment.",
        "no_match": "I searched our verified plant pathology database and could not find an exact crop/disease match for your question. Try naming a supported crop (e.g., Tomato, Potato, Apple, Corn, Grape, Bell Pepper, Squash, Peach, Strawberry, Cherry, Orange) or disease.",
    },
    "te": {
        "disclaimer": "ప్రాథమిక సలహా (Preliminary Advisory): రసాయన మందులు వాడే ముందు స్థానిక వ్యవసాయ అధికారితో నిర్ధారించి, అధికారిక లేబుల్ సూచనలను పాటించండి.",
        "no_match": "మీ ప్రశ్నకు సరిపోయే ఖచ్చితమైన పంట లేదా వ్యాధి వివరాలు డేటాబేస్‌లో కనిపించలేదు. దయచేసి టొమాటో, బంగాళాదుంప, ఆపిల్, మొక్కజొన్న, ద్రాక్ష వంటి పంట పేరును పేర్కొనండి.",
    },
    "hi": {
        "disclaimer": "प्रारंभिक सलाह (Preliminary Advisory): किसी भी रासायनिक उपचार से पहले स्थानीय कृषि विशेषज्ञ से पुष्टि करें और पंजीकृत उत्पाद लेबल के निर्देश पढ़ें।",
        "no_match": "आपके प्रश्न के लिए डेटाबेस में सटीक फसल या रोग विवरण नहीं मिला। कृपया टमाटर, आलू, सेब, मक्का, अंगूर जैसी फसल या रोग का नाम लिखें।",
    },
}


def _score_disease_match(question_lower: str, disease: Disease, context_lower: str) -> int:
    score = 0
    tokens = set(re.findall(r"[a-z0-9]+", question_lower + " " + context_lower))
    crop_name = disease.crop.name.lower() if disease.crop else ""
    disease_name = disease.name.lower()

    if crop_name and crop_name in question_lower:
        score += 6
    if crop_name and crop_name in context_lower:
        score += 4
    if disease_name in question_lower or disease_name in context_lower:
        score += 10
    if disease.plantvillage_label.lower() in context_lower:
        score += 12

    for word in re.findall(r"[a-z0-9]+", disease_name):
        if len(word) > 3 and word in tokens:
            score += 3
    for word in re.findall(r"[a-z0-9]+", disease.visual_symptoms.lower()):
        if len(word) > 4 and word in tokens:
            score += 1

    if disease.is_healthy and "healthy" not in tokens:
        score -= 3
    return score


def answer_agricultural_question(
    db: Session,
    question: str,
    language: str = "en",
    disease_context: Optional[str] = None,
) -> Dict[str, Any]:
    """Retrieve verified disease, symptom, prevention, and treatment guidance."""
    q_lower = question.lower().strip()
    ctx_lower = (disease_context or "").lower().strip()
    lang_pack = LANG_HEADERS.get(language, LANG_HEADERS["en"])

    diseases = db.query(Disease).join(Crop).all()
    scored = sorted(
        ((_score_disease_match(q_lower, d, ctx_lower), d) for d in diseases),
        key=lambda x: x[0],
        reverse=True,
    )

    best_score, best_disease = scored[0] if scored else (0, None)

    if not best_disease or best_score < 3:
        supported = ", ".join(c.name for c in db.query(Crop).order_by(Crop.name).all())
        return {
            "answer": f"{lang_pack['no_match']}\n\nSupported crops: {supported}.",
            "matched_disease": None,
            "matched_crop": None,
            "sources": [],
            "disclaimer": lang_pack["disclaimer"],
        }

    treatment: Optional[Treatment] = (
        db.query(Treatment).filter(Treatment.disease_id == best_disease.id).first()
    )

    sections: List[str] = []
    if language == "te":
        sections.append(
            f"గుర్తించబడిన పంట మరియు వ్యాధి: {best_disease.crop.name} — {best_disease.name} ({best_disease.pathogen_scientific_name})"
        )
    elif language == "hi":
        sections.append(
            f"फसल और रोग विवरण: {best_disease.crop.name} — {best_disease.name} ({best_disease.pathogen_scientific_name})"
        )
    else:
        sections.append(
            f"**{best_disease.name}** ({best_disease.crop.name}) — Pathogen: *{best_disease.pathogen_scientific_name}* ({best_disease.pathogen_type})"
        )

    asking_treatment = any(
        w in q_lower
        for w in (
            "treat",
            "cure",
            "spray",
            "pesticide",
            "fungicide",
            "chemical",
            "organic",
            "manage",
            "control",
            "medicine",
            "నివారణ",
            "మందు",
            "उपाय",
            "दवा",
        )
    )
    asking_symptoms = any(
        w in q_lower for w in ("symptom", "look", "spot", "leaf", "sign", "identify", "లక్షణాలు", "लक्षण")
    )
    asking_prevent = any(
        w in q_lower for w in ("prevent", "avoid", "stop", "weather", "spread", "cause", "నిరోధ", "बचाव")
    )

    if asking_symptoms or (not asking_treatment and not asking_prevent):
        sections.append(f"**Symptoms:** {best_disease.visual_symptoms}")
        sections.append(f"**Early vs Advanced:** Early: {best_disease.early_symptoms} | Advanced: {best_disease.advanced_symptoms}")

    if asking_prevent or (not asking_treatment and not asking_symptoms):
        sections.append(f"**Causes & Conditions:** {best_disease.causes_and_transmission} Favorable conditions: {best_disease.favorable_conditions}")
        sections.append(f"**Prevention Tips:** {best_disease.prevention_tips}")

    if asking_treatment or (not asking_symptoms and not asking_prevent):
        if treatment:
            sections.append(f"**Non-Chemical & Cultural Management:** {treatment.non_chemical_management}")
            sections.append(f"**Organic & Biological Options:** {treatment.organic_options} | Biological: {treatment.biological_control}")
            sections.append(f"**Reference Active Ingredients:** {treatment.active_ingredients}")
            sections.append(f"**Product & Label Note:** {treatment.verified_product_examples}")
            sections.append(f"**Safety Precautions:** {treatment.safety_precautions}")
        else:
            sections.append(f"**Management:** {best_disease.cultural_management} {best_disease.organic_management}")

    return {
        "answer": "\n\n".join(sections),
        "matched_disease": best_disease.name,
        "matched_crop": best_disease.crop.name,
        "sources": [best_disease.source_reference],
        "disclaimer": lang_pack["disclaimer"],
    }
