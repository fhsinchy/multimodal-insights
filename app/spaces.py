import uuid

import boto3

from app.config import settings


def get_spaces_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.SPACES_ENDPOINT,
        aws_access_key_id=settings.SPACES_KEY,
        aws_secret_access_key=settings.SPACES_SECRET,
    )


def upload_file(file_bytes: bytes, original_filename: str, content_type: str) -> dict:
    client = get_spaces_client()

    extension = original_filename.rsplit(".", 1)[-1] if "." in original_filename else "bin"
    key = f"uploads/{uuid.uuid4().hex}.{extension}"

    client.put_object(
        Bucket=settings.SPACES_BUCKET,
        Key=key,
        Body=file_bytes,
        ContentType=content_type,
        ACL="public-read",
    )

    url = f"{settings.SPACES_ENDPOINT}/{settings.SPACES_BUCKET}/{key}"

    return {"key": key, "url": url}
