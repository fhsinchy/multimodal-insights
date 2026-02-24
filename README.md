# Multi-Modal Insights API

Upload images, run vision model inference via the Groq API, and store the structured results in MongoDB. Query by detected label, confidence threshold, or processing status. Aggregate label frequency and average confidence across your dataset.

Built as the companion project for the DigitalOcean tutorial: *Serving Multi-Modal Insights: Post-Inference Storage and Querying with MongoDB*.

## Architecture

```
Client ──► POST /upload ──► DigitalOcean Spaces (image storage)
                │
                ├──► MongoDB (insert pending document)
                │
                └──► Background task
                        │
                        ├──► Download image from Spaces
                        ├──► Groq API (Llama 4 Scout vision model)
                        └──► MongoDB (update document with inference results)
```

## Project structure

```
multimodal-insights/
├── .env.example        # Template for environment variables
├── .gitignore
├── requirements.txt
├── README.md
└── app/
    ├── __init__.py
    ├── config.py       # Pydantic settings (loads .env)
    ├── spaces.py       # DigitalOcean Spaces upload helper (boto3)
    ├── database.py     # MongoDB connection, CRUD, indexes, aggregation pipelines
    ├── models.py       # Pydantic models for API request/response validation
    ├── inference.py    # Groq API call with structured JSON output
    ├── pipeline.py     # Background task: download → infer → update MongoDB
    └── main.py         # FastAPI app with all endpoints
```

## Prerequisites

- Python 3.10+
- A DigitalOcean Spaces bucket (or any S3-compatible object storage)
- A MongoDB Atlas cluster or local MongoDB instance
- A Groq API key ([console.groq.com/keys](https://console.groq.com/keys))

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy the environment template and fill in your credentials:

```bash
cp .env.example .env
```

4. Start the server:

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Interactive docs are at `http://127.0.0.1:8000/docs`.

## Environment variables

| Variable | Description |
|---|---|
| `SPACES_KEY` | S3-compatible storage access key |
| `SPACES_SECRET` | S3-compatible storage secret key |
| `SPACES_ENDPOINT` | Storage endpoint URL (e.g. `https://nyc3.digitaloceanspaces.com`) |
| `SPACES_BUCKET` | Bucket name |
| `GROQ_API_KEY` | Groq API key |
| `MONGODB_URI` | MongoDB connection string |
| `MONGODB_DB` | Database name (defaults to `multimodal_insights`) |

## API endpoints

### Upload

**`POST /upload`** - Upload an image for analysis.

Send a multipart file upload. The image goes to Spaces, a pending document gets inserted in MongoDB, and inference runs as a background task. The response comes back immediately with the asset ID.

```bash
curl -X POST http://127.0.0.1:8000/upload -F "file=@photo.jpg;type=image/jpeg"
```

```json
{
  "asset_id": "679e8f3a2c1d4e5f6a7b8c9d",
  "status": "pending",
  "spaces_url": "https://nyc3.digitaloceanspaces.com/bucket/uploads/abc123.jpg"
}
```

### Query

**`GET /assets`** - List assets with optional filters.

| Parameter | Type | Description |
|---|---|---|
| `label` | string | Filter by detected object label |
| `min_confidence` | float | Minimum confidence threshold (0.0-1.0) |
| `status` | string | Filter by status (`pending`, `completed`, `failed`) |
| `skip` | int | Pagination offset (default: 0) |
| `limit` | int | Page size (default: 20) |

When both `label` and `min_confidence` are provided, the query uses MongoDB's `$elemMatch` to match both conditions on the same array element.

```bash
curl "http://127.0.0.1:8000/assets?label=cars&min_confidence=0.9"
```

**`GET /assets/{asset_id}`** - Retrieve a single asset by ID.

```bash
curl http://127.0.0.1:8000/assets/679e8f3a2c1d4e5f6a7b8c9d
```

### Aggregation

**`GET /insights/labels`** - Label frequency across all completed assets, sorted by count.

```bash
curl http://127.0.0.1:8000/insights/labels
```

```json
[
  {"label": "buildings", "count": 3},
  {"label": "cars", "count": 2},
  {"label": "people", "count": 2}
]
```

**`GET /insights/confidence`** - Average confidence per label, sorted descending.

```bash
curl http://127.0.0.1:8000/insights/confidence
```

```json
[
  {"label": "dog", "average_confidence": 0.99},
  {"label": "buildings", "average_confidence": 0.98},
  {"label": "cars", "average_confidence": 0.92}
]
```

## MongoDB document schema

Each uploaded image is stored as a single document in the `assets` collection:

```json
{
  "_id": ObjectId("..."),
  "filename": "photo.jpg",
  "spaces_key": "uploads/abc123.jpg",
  "spaces_url": "https://nyc3.digitaloceanspaces.com/bucket/uploads/abc123.jpg",
  "status": "completed",
  "inference": {
    "caption": "a busy city street with tall buildings and cars",
    "labels": [
      {"name": "cars", "confidence": 0.92},
      {"name": "buildings", "confidence": 0.98}
    ]
  },
  "error": null,
  "created_at": ISODate("..."),
  "updated_at": ISODate("...")
}
```

Indexes are created on `inference.labels.name`, `inference.labels.confidence`, and `status` at application startup.

## Inference model

The application calls Groq's `meta-llama/llama-4-scout-17b-16e-instruct` model. One API call returns a caption and a list of detected objects with confidence scores.

To use a different model or provider, edit `app/inference.py`. The rest of the application only cares about the dictionary that `run_inference` returns.
