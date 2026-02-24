from pydantic import BaseModel


class Label(BaseModel):
    name: str
    confidence: float


class InferenceResult(BaseModel):
    caption: str
    labels: list[Label]


class UploadResponse(BaseModel):
    asset_id: str
    status: str
    spaces_url: str


class AssetResponse(BaseModel):
    id: str
    filename: str
    spaces_key: str
    spaces_url: str
    status: str
    inference: InferenceResult | None = None
    error: str | None = None


class AssetListResponse(BaseModel):
    assets: list[AssetResponse]
    total: int
    skip: int
    limit: int


class LabelCount(BaseModel):
    label: str
    count: int


class LabelConfidence(BaseModel):
    label: str
    average_confidence: float
