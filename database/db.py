from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from pymongo import MongoClient


load_dotenv()


class PatientRepository:
    def __init__(self, collection: Any):
        self.collection = collection
        self.collection.create_index("email_address", unique=True)

    def create_patient(self, document: dict) -> str:
        result = self.collection.insert_one(document)
        return str(result.inserted_id)

    def list_patients(self) -> list[dict]:
        return list(self.collection.find().sort("_id", -1))

    def update_patient(self, patient_id: str, document: dict) -> None:
        from bson import ObjectId

        self.collection.update_one({"_id": ObjectId(patient_id)}, {"$set": document})

    def delete_patient(self, patient_id: str) -> None:
        from bson import ObjectId

        self.collection.delete_one({"_id": ObjectId(patient_id)})


def get_repository() -> PatientRepository:
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    mongo_db = os.getenv("MONGODB_DB", "mira_health")
    mongo_collection = os.getenv("MONGODB_COLLECTION", "patients")

    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    collection = client[mongo_db][mongo_collection]
    return PatientRepository(collection)
