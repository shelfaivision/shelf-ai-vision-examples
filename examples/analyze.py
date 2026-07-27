from __future__ import annotations

import argparse
import json
import os

from dotenv import load_dotenv

from shelf_ai_vision_examples import ShelfAIClient, image_payload_from_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a retail shelf image.")
    parser.add_argument("image", help="Path to a JPEG, PNG, or WEBP shelf image")
    parser.add_argument("--output", help="Optional path for the JSON response")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("RAPIDAPI_KEY", "")
    image = image_payload_from_path(args.image)

    with ShelfAIClient(api_key) as client:
        result = client.analyze(image)

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as output_file:
            output_file.write(f"{rendered}\n")
        print(f"Saved analysis to {args.output}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
