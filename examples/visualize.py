from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from shelf_ai_vision_examples import ShelfAIClient, image_payload_from_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render product boxes on a shelf image.")
    parser.add_argument("image", help="Path to a JPEG, PNG, or WEBP shelf image")
    parser.add_argument(
        "--output",
        default="shelf-annotated.jpg",
        help="Output image path (default: shelf-annotated.jpg)",
    )
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("RAPIDAPI_KEY", "")
    image = image_payload_from_path(args.image)

    with ShelfAIClient(api_key) as client:
        result = client.visualize(image)

    output_path = Path(args.output)
    output_path.write_bytes(result.data)
    count = f", {result.detections_count} detections" if result.detections_count is not None else ""
    print(f"Saved {output_path}{count}")


if __name__ == "__main__":
    main()
