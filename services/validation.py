from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class PatientFormData:
    full_name: str
    date_of_birth: date
    email_address: str
    glucose: float
    haemoglobin: float
    cholesterol: float

    def to_document(self, remarks: str) -> dict:
        return {
            "full_name": self.full_name,
            "date_of_birth": self.date_of_birth.isoformat(),
            "email_address": self.email_address.lower(),
            "glucose": self.glucose,
            "haemoglobin": self.haemoglobin,
            "cholesterol": self.cholesterol,
            "remarks": remarks,
        }


def _to_float(field_name: str, value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be numeric.") from exc


def validate_patient_form(
    *,
    full_name: str,
    date_of_birth: date,
    email_address: str,
    glucose: str,
    haemoglobin: str,
    cholesterol: str,
) -> PatientFormData:
    cleaned_name = (full_name or "").strip()
    if not cleaned_name:
        raise ValidationError("Full Name is required.")

    if not isinstance(date_of_birth, date):
        raise ValidationError("Date of Birth is required.")
    if date_of_birth >= date.today():
        raise ValidationError("Date of Birth must be before today.")

    cleaned_email = (email_address or "").strip()
    if not EMAIL_PATTERN.match(cleaned_email):
        raise ValidationError("Please enter a valid email address.")

    glucose_value = _to_float("Glucose", glucose)
    haemoglobin_value = _to_float("Haemoglobin", haemoglobin)
    cholesterol_value = _to_float("Cholesterol", cholesterol)

    return PatientFormData(
        full_name=cleaned_name,
        date_of_birth=date_of_birth,
        email_address=cleaned_email,
        glucose=glucose_value,
        haemoglobin=haemoglobin_value,
        cholesterol=cholesterol_value,
    )
