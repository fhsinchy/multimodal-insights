import requests

from app.database import mark_asset_failed, update_asset_inference
from app.inference import run_inference


def process_asset(asset_id: str, spaces_url: str):
    try:
        response = requests.get(spaces_url, timeout=30)
        response.raise_for_status()
        image_bytes = response.content

        inference_result = run_inference(image_bytes)
        update_asset_inference(asset_id, inference_result)

    except Exception as exc:
        mark_asset_failed(asset_id, str(exc))
