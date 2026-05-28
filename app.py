import streamlit as st
from datetime import date, datetime, timedelta

import pandas as pd
from pymongo.errors import DuplicateKeyError

from database.db import PatientRepository, get_repository
from services.ai_remarks import generate_remarks
from services.validation import ValidationError, validate_patient_form


st.set_page_config(
    page_title="MIRA Health Prediction",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

DOB_MIN_DATE = date(1900, 1, 1)
DOB_DEFAULT_DATE = None


def initialize_state() -> None:
    if "selected_patient_id" not in st.session_state:
        st.session_state.selected_patient_id = None
    if "form_mode" not in st.session_state:
        st.session_state.form_mode = "Create"
    if "patient_dob" not in st.session_state:
        st.session_state.patient_dob = DOB_DEFAULT_DATE
    if "patient_name" not in st.session_state:
        st.session_state.patient_name = ""
    if "patient_email" not in st.session_state:
        st.session_state.patient_email = ""
    if "patient_glucose" not in st.session_state:
        st.session_state.patient_glucose = ""
    if "patient_haemoglobin" not in st.session_state:
        st.session_state.patient_haemoglobin = ""
    if "patient_cholesterol" not in st.session_state:
        st.session_state.patient_cholesterol = ""
    if "patient_remarks" not in st.session_state:
        st.session_state.patient_remarks = ""
    if "pending_form_values" not in st.session_state:
        st.session_state.pending_form_values = None
    if "flash_message" not in st.session_state:
        st.session_state.flash_message = ""


def default_form_values() -> dict:
    return {
        "form_mode": "Create",
        "selected_patient_id": None,
        "patient_name": "",
        "patient_dob": DOB_DEFAULT_DATE,
        "patient_email": "",
        "patient_glucose": "",
        "patient_haemoglobin": "",
        "patient_cholesterol": "",
        "patient_remarks": "",
    }


def form_values_from_record(record: dict) -> dict:
    dob_value = record.get("date_of_birth")
    if isinstance(dob_value, str):
        patient_dob = date.fromisoformat(dob_value)
    elif isinstance(dob_value, datetime):
        patient_dob = dob_value.date()
    elif isinstance(dob_value, date):
        patient_dob = dob_value
    else:
        patient_dob = DOB_DEFAULT_DATE

    return {
        "form_mode": "Update",
        "selected_patient_id": str(record["_id"]),
        "patient_name": record.get("full_name", ""),
        "patient_dob": patient_dob,
        "patient_email": record.get("email_address", ""),
        "patient_glucose": str(record.get("glucose", "")),
        "patient_haemoglobin": str(record.get("haemoglobin", "")),
        "patient_cholesterol": str(record.get("cholesterol", "")),
        "patient_remarks": record.get("remarks", ""),
    }


def queue_form_values(values: dict, flash_message: str = "") -> None:
    st.session_state.pending_form_values = values
    st.session_state.flash_message = flash_message


def apply_pending_form_values() -> None:
    pending_values = st.session_state.get("pending_form_values")
    if not pending_values:
        return

    for key, value in pending_values.items():
        st.session_state[key] = value
    st.session_state.pending_form_values = None


def render_flash_message() -> None:
    if not st.session_state.flash_message:
        return

    st.success(st.session_state.flash_message)
    st.session_state.flash_message = ""


def render_header() -> None:
    st.markdown(
        """
        <style>
        .hero {
            padding: 1.2rem 1.4rem;
            border-radius: 1.1rem;
            background: linear-gradient(135deg, #0f172a 0%, #134e4a 50%, #0f766e 100%);
            color: white;
            box-shadow: 0 12px 40px rgba(15, 23, 42, 0.18);
            margin-bottom: 1rem;
        }
        .hero h1 { margin: 0; font-size: 2.1rem; }
        .hero p { margin: 0.4rem 0 0 0; opacity: 0.92; }
        .card {
            padding: 1rem;
            border-radius: 1rem;
            background: white;
            border: 1px solid #e5e7eb;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.06);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="hero">
            <h1>MIRA Health Prediction</h1>
            <p>Patient CRUD app with MongoDB storage and AI-assisted health remarks.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metrics(repo: PatientRepository) -> None:
    records = repo.list_patients()
    total = len(records)
    high_glucose = sum(1 for r in records if float(r.get("glucose", 0) or 0) >= 126)
    high_cholesterol = sum(1 for r in records if float(r.get("cholesterol", 0) or 0) >= 200)
    col1, col2, col3 = st.columns(3)
    col1.metric("Total patients", total)
    col2.metric("High glucose cases", high_glucose)
    col3.metric("High cholesterol cases", high_cholesterol)


def patient_form(repo: PatientRepository) -> None:
    st.subheader(f"{st.session_state.form_mode} patient")
    with st.form("patient_form", clear_on_submit=False):
        name = st.text_input(
            "Full Name",
            key="patient_name",
            placeholder="Example: Priya Sharma",
        )
        dob = st.date_input(
            "Date of Birth",
            key="patient_dob",
            value=None,
            min_value=DOB_MIN_DATE,
            max_value=date.today() - timedelta(days=1),
            help="Select a past date. Today and future dates are not allowed.",
        )
        email = st.text_input(
            "Email Address",
            key="patient_email",
            placeholder="Example: priya@example.com",
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            glucose = st.text_input(
                "Glucose",
                key="patient_glucose",
                placeholder="Example: 95",
            )
        with c2:
            haemoglobin = st.text_input(
                "Haemoglobin",
                key="patient_haemoglobin",
                placeholder="Example: 13.5",
            )
        with c3:
            cholesterol = st.text_input(
                "Cholesterol",
                key="patient_cholesterol",
                placeholder="Example: 180",
            )

        submitted = st.form_submit_button("Save record")

    if not submitted:
        return

    try:
        form_data = validate_patient_form(
            full_name=name,
            date_of_birth=dob,
            email_address=email,
            glucose=glucose,
            haemoglobin=haemoglobin,
            cholesterol=cholesterol,
        )
    except ValidationError as exc:
        st.error(str(exc))
        return

    remarks = generate_remarks(form_data)
    payload = form_data.to_document(remarks=remarks)

    try:
        if st.session_state.form_mode == "Update" and st.session_state.selected_patient_id:
            repo.update_patient(st.session_state.selected_patient_id, payload)
            message = "Patient record updated successfully."
        else:
            repo.create_patient(payload)
            message = "Patient record created successfully."
    except DuplicateKeyError:
        st.error("That email address already exists. Please use a unique email.")
        return

    queue_form_values(default_form_values(), message)
    st.rerun()


def records_panel(repo: PatientRepository) -> None:
    st.subheader("Patient records")
    records = repo.list_patients()

    if not records:
        st.info("No records found yet. Add the first patient using the form.")
        return

    display_rows = []
    for record in records:
        display_rows.append(
            {
                "ID": str(record["_id"]),
                "Full Name": record.get("full_name", ""),
                "DOB": record.get("date_of_birth", ""),
                "Email": record.get("email_address", ""),
                "Glucose": record.get("glucose", ""),
                "Haemoglobin": record.get("haemoglobin", ""),
                "Cholesterol": record.get("cholesterol", ""),
                "Remarks": record.get("remarks", ""),
            }
        )
    st.dataframe(
        pd.DataFrame(display_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "ID": st.column_config.TextColumn("ID", width="small"),
            "Full Name": st.column_config.TextColumn("Full Name", width="medium"),
            "Email": st.column_config.TextColumn("Email", width="medium"),
            "Remarks": st.column_config.TextColumn("Remarks", width="large"),
        },
    )

    lookup = {
        f'{record.get("full_name", "")} | {record.get("email_address", "")} | {str(record["_id"])[-6:]}': record
        for record in records
    }
    selection = st.selectbox("Select a patient to edit or delete", options=list(lookup.keys()))
    selected_record = lookup[selection]
    st.text_area(
        "Full Remarks",
        value=selected_record.get("remarks", ""),
        height=110,
        disabled=True,
    )

    edit_col, delete_col, refresh_col = st.columns(3)
    with edit_col:
        if st.button("Load into form"):
            queue_form_values(form_values_from_record(selected_record))
            st.rerun()
    with delete_col:
        if st.button("Delete record", type="secondary"):
            repo.delete_patient(str(selected_record["_id"]))
            queue_form_values(default_form_values(), "Patient record deleted.")
            st.rerun()
    with refresh_col:
        if st.button("Clear form"):
            queue_form_values(default_form_values())
            st.rerun()


def sidebar_help() -> None:
    st.sidebar.title("Project Notes")
    st.sidebar.write("This app uses:")
    st.sidebar.write("- Streamlit for the UI")
    st.sidebar.write("- Python service layer for validation and AI remarks")
    st.sidebar.write("- MongoDB for persistent storage")
    st.sidebar.write("- Hugging Face Inference API when a token is configured")
    st.sidebar.divider()
    st.sidebar.caption("Tip: create a `.env` file by taking refernece as .env example before running.")


def main() -> None:
    initialize_state()
    apply_pending_form_values()
    sidebar_help()
    render_header()
    render_flash_message()

    try:
        repo = get_repository()
    except Exception as exc:  
        st.error(f"Database connection failed: {exc}")
        st.stop()

    render_metrics(repo)
    left, right = st.columns([1.1, 1.4], gap="large")
    with left:
        patient_form(repo)
    with right:
        records_panel(repo)


if __name__ == "__main__":
    main()
