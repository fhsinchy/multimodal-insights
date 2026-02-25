from datetime import datetime, timezone

from bson import ObjectId
from pymongo import MongoClient

from app.config import settings

client = MongoClient(settings.MONGODB_URI, appname="devrel-tutorial-multimodal-insights")
db = client[settings.MONGODB_DB]
assets_collection = db["assets"]


def create_indexes():
    assets_collection.create_index("inference.labels.name")
    assets_collection.create_index("inference.labels.confidence")
    assets_collection.create_index("status")


def insert_pending_asset(filename: str, spaces_key: str, spaces_url: str) -> str:
    doc = {
        "filename": filename,
        "spaces_key": spaces_key,
        "spaces_url": spaces_url,
        "status": "pending",
        "inference": None,
        "error": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    result = assets_collection.insert_one(doc)
    return str(result.inserted_id)


def update_asset_inference(asset_id: str, inference: dict):
    assets_collection.update_one(
        {"_id": ObjectId(asset_id)},
        {
            "$set": {
                "status": "completed",
                "inference": inference,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )


def mark_asset_failed(asset_id: str, error_message: str):
    assets_collection.update_one(
        {"_id": ObjectId(asset_id)},
        {
            "$set": {
                "status": "failed",
                "error": error_message,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )


def get_asset(asset_id: str) -> dict | None:
    doc = assets_collection.find_one({"_id": ObjectId(asset_id)})
    if doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


def query_assets(
    label: str | None = None,
    min_confidence: float | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[dict], int]:
    query = {}

    if status:
        query["status"] = status

    if label and min_confidence is not None:
        query["inference.labels"] = {
            "$elemMatch": {"name": label, "confidence": {"$gte": min_confidence}}
        }
    elif label:
        query["inference.labels.name"] = label
    elif min_confidence is not None:
        query["inference.labels.confidence"] = {"$gte": min_confidence}

    total = assets_collection.count_documents(query)
    cursor = assets_collection.find(query).skip(skip).limit(limit)

    results = []
    for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        results.append(doc)

    return results, total


def aggregate_label_counts() -> list[dict]:
    pipeline = [
        {"$match": {"status": "completed"}},
        {"$unwind": "$inference.labels"},
        {"$group": {"_id": "$inference.labels.name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$project": {"_id": 0, "label": "$_id", "count": 1}},
    ]
    return list(assets_collection.aggregate(pipeline))


def aggregate_avg_confidence() -> list[dict]:
    pipeline = [
        {"$match": {"status": "completed"}},
        {"$unwind": "$inference.labels"},
        {
            "$group": {
                "_id": "$inference.labels.name",
                "average_confidence": {"$avg": "$inference.labels.confidence"},
            }
        },
        {"$sort": {"average_confidence": -1}},
        {
            "$project": {
                "_id": 0,
                "label": "$_id",
                "average_confidence": {"$round": ["$average_confidence", 4]},
            }
        },
    ]
    return list(assets_collection.aggregate(pipeline))
