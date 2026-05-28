from __future__ import annotations

import os
from datetime import date
from typing import Final

import requests

from services.validation import PatientFormData


HF_API_URL: Final = "https://api-inference.huggingface.co/models/{model}"


def _local_risk_assessment(data: PatientFormData) -> str:
    score = 0
    reasons = []
    normal_notes = []

    if data.haemoglobin < 7:
        score += 3
        reasons.append("critically low haemoglobin")
    elif data.haemoglobin < 12:
        score += 2
        reasons.append("low haemoglobin")

    if data.glucose < 70:
        score += 2
        reasons.append("low glucose")

    if data.glucose >= 126:
        score += 2
        reasons.append("elevated glucose")
    elif data.glucose >= 100:
        score += 1
        reasons.append("borderline glucose")

    if data.cholesterol >= 240:
        score += 2
        reasons.append("high cholesterol")
    elif data.cholesterol >= 200:
        score += 1
        reasons.append("borderline cholesterol")
    else:
        normal_notes.append("cholesterol is within the desirable range")

    if score >= 4 or data.haemoglobin < 7:
        normal_text = f" {', '.join(normal_notes).capitalize()}." if normal_notes else ""
        return f"High risk profile based on {', '.join(reasons)}.{normal_text} Recommend medical review."
    if score >= 2:
        normal_text = f" {', '.join(normal_notes).capitalize()}." if normal_notes else ""
        return f"Moderate risk indicators noted: {', '.join(reasons)}.{normal_text} Monitor and follow up."
    return "Values are within a relatively safer range, but clinical review is still recommended."


def _age_from_dob(dob: date) -> int:
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _hugging_face_remarks(data: PatientFormData) -> str:
    token = os.getenv("HF_TOKEN", "").strip()
    model = os.getenv("HF_MODEL", "khazarai/Bio-8B-it").strip()
    if not token:
        return _local_risk_assessment(data)

    prompt = (
        "You are a medical assistant generating a short clinical risk summary from blood test values. "
        "Return exactly one concise sentence. "
        "Mention only the most likely risk or indicate normal findings if values appear normal. "
        "Do not mention that you are an AI. "
        "Do not provide explanations, recommendations, bullet points, or references. "
        "Use simple and professional clinical language. "
        f"Patient data: age={_age_from_dob(data.date_of_birth)}, glucose={data.glucose}, "
        f"haemoglobin={data.haemoglobin}, cholesterol={data.cholesterol}."
    )

    response = requests.post(
        HF_API_URL.format(model=model),
        headers={"Authorization": f"Bearer {token}"},
        json={
            "inputs": prompt,
            "parameters": {"max_new_tokens": 60, "temperature": 0.2},
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()

    if isinstance(payload, list) and payload:
        item = payload[0]
        if isinstance(item, dict):
            generated = item.get("generated_text") or item.get("summary_text")
            if generated:
                return str(generated).strip().splitlines()[0][:240]

    return _local_risk_assessment(data)


def generate_remarks(data: PatientFormData) -> str:
    try:
        return _hugging_face_remarks(data)
    except Exception:
        return _local_risk_assessment(data)
