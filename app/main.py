from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile

from app.database import (
    aggregate_avg_confidence,
    aggregate_label_counts,
    create_indexes,
    get_asset,
    insert_pending_asset,
    query_assets,
)
from app.models import (
    AssetListResponse,
    AssetResponse,
    LabelConfidence,
    LabelCount,
    UploadResponse,
)
from app.pipeline import process_asset
from app.spaces import upload_file


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_indexes()
    yield


app = FastAPI(
    title="Multi-Modal Insights API",
    description="Upload images, run inference, and query structured results from MongoDB.",
    lifespan=lifespan,
)


@app.post("/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile, background_tasks: BackgroundTasks):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    file_bytes = await file.read()
    result = upload_file(file_bytes, file.filename, file.content_type)

    asset_id = insert_pending_asset(
        filename=file.filename,
        spaces_key=result["key"],
        spaces_url=result["url"],
    )

    background_tasks.add_task(process_asset, asset_id, result["url"])

    return UploadResponse(
        asset_id=asset_id,
        status="pending",
        spaces_url=result["url"],
    )


@app.get("/assets", response_model=AssetListResponse)
async def list_assets(
    label: str | None = None,
    min_confidence: float | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
):
    results, total = query_assets(
        label=label,
        min_confidence=min_confidence,
        status=status,
        skip=skip,
        limit=limit,
    )

    assets = []
    for doc in results:
        assets.append(AssetResponse(**doc))

    return AssetListResponse(assets=assets, total=total, skip=skip, limit=limit)


@app.get("/assets/{asset_id}", response_model=AssetResponse)
async def get_single_asset(asset_id: str):
    doc = get_asset(asset_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Asset not found.")
    return AssetResponse(**doc)


@app.get("/insights/labels", response_model=list[LabelCount])
async def label_counts():
    return aggregate_label_counts()


@app.get("/insights/confidence", response_model=list[LabelConfidence])
async def label_confidence():
    return aggregate_avg_confidence()
