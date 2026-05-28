# MIRA Health Prediction

A Streamlit-based patient CRUD app with MongoDB storage and AI-assisted clinical remarks.

## Project Overview

MIRA Health Prediction allows users to create, view, update, and delete patient records. Blood test values are used to generate a clinical risk summary through a Hugging Face inference API when configured, with a local fallback heuristic if no API token is provided.

## Features

- Add and edit patient records with name, email, date of birth, glucose, haemoglobin, and cholesterol.
- Validate required fields and numeric lab values.
- Store patient records in MongoDB.
- Generate a short clinical risk remark via Hugging Face inference API when `HF_TOKEN` is configured.
- Fall back to an internal risk heuristic when no external API token is available.
- Display summary metrics for total patients, high glucose cases, and high cholesterol cases.

## Tech Stack

- Frontend: Streamlit
- Backend: Python
- Database: MongoDB
- AI/ML: Hugging Face Inference API (`khazarai/Bio-8B-it` by default)

## Setup Instructions

1. Clone the repository.
2. Create and activate a virtual environment.
3. Install dependencies:

```
pip install -r requirements.txt
```

4. Copy the example environment file:

`''
cp .env.example .env
```

5. Update `.env` with your actual values

## Run the App

```bash
streamlit run app.py
```

Open the URL shown by Streamlit in your browser.

## Screenshots

![Dashboard screenshot](screenshots/dashboard.png)


## API Used

- External AI: Hugging Face Inference API
- Endpoint: `https://api-inference.huggingface.co/models/{model}`
- Model: `khazarai/Bio-8B-it` by default

When `HF_TOKEN` is not set, the app uses a local heuristic fallback to generate remarks.

## Notes

- The app supports MongoDB Atlas and local MongoDB instances.

