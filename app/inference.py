import base64
import json

import requests

from app.config import settings

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

SYSTEM_PROMPT = """You are an image analysis assistant. Analyze the provided image and return a JSON object with exactly this structure:

{
  "caption": "a one-sentence description of the image",
  "labels": [
    {"name": "object_name", "confidence": 0.95},
    {"name": "another_object", "confidence": 0.82}
  ]
}

Rules:
- The caption should be a single, concise sentence describing the image content.
- The labels array should list every distinct object you can identify in the image.
- Confidence should be a float between 0.0 and 1.0 representing how certain you are the object is present.
- Use lowercase for all label names.
- Return ONLY the JSON object, no other text."""


def run_inference(image_bytes: bytes) -> dict:
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    response = requests.post(
        GROQ_API_URL,
        headers={
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": VISION_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Analyze this image."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{b64_image}",
                            },
                        },
                    ],
                },
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        },
        timeout=60,
    )
    response.raise_for_status()

    content = response.json()["choices"][0]["message"]["content"]
    result = json.loads(content)

    labels = []
    for label in result.get("labels", []):
        labels.append(
            {
                "name": label["name"],
                "confidence": round(float(label["confidence"]), 4),
            }
        )

    return {
        "caption": result["caption"],
        "labels": labels,
    }
