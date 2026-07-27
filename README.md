<p align="center">
  <img src="assets/logo.svg" width="76" alt="Shelf AI Vision logo">
</p>

<h1 align="center">Shelf AI Vision Examples</h1>

<p align="center">
  A ready-to-run Streamlit explorer and small Python client for turning retail
  shelf photos into structured detections or annotated images.
</p>

<p align="center">
  <a href="https://github.com/shelfaivision/shelf-ai-vision-examples/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/shelfaivision/shelf-ai-vision-examples/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-167ea3">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-e65f2b"></a>
</p>

![Shelf AI Vision Streamlit explorer](assets/app-preview.png)

The app uploads one JPEG, PNG, or WEBP image to the
[Shelf AI Vision API on RapidAPI](https://rapidapi.com/Erasable5040/api/shelf-ai-vision).
Choose between:

- **Visualize image** — receive a review-ready image with product boxes and labels.
- **Analyze JSON** — inspect bounding boxes, confidence scores, and product attributes.

The example sends exactly one API request when you click Run. It does not
automatically retry and spend another request after an error.

Want to see an annotated result before getting an API key?
[Try the live browser demo](https://shelfaivision.com/#try-demo), then return
here when you are ready to integrate structured analysis or visualization.

## Example result

The repository includes a brand-neutral synthetic shelf image and the
annotated response returned by Shelf AI Vision:

| Input | Annotated result |
| --- | --- |
| ![Synthetic retail shelf input](assets/sample-shelf.jpg) | ![Shelf AI Vision annotated result](assets/sample-shelf-annotated.jpg) |

The example output contains 75 detected shelf items. The primary preview uses
the public demo's label-limited renderer for readability. You can also inspect
the [full authenticated `/v1/visualize` PNG](assets/sample-shelf-visualize-full.png),
which preserves detailed labels for all 75 detections. See
[assets/README.md](assets/README.md) for provenance.

## Quick start

### 1. Get a RapidAPI key

Subscribe to a plan on the
[Shelf AI Vision listing](https://rapidapi.com/Erasable5040/api/shelf-ai-vision),
then copy your RapidAPI application key.

### 2. Run the app

```bash
git clone https://github.com/shelfaivision/shelf-ai-vision-examples.git
cd shelf-ai-vision-examples

python -m venv .venv
source .venv/bin/activate
python -m pip install -e .

cp .env.example .env
# Set RAPIDAPI_KEY in .env, then:
streamlit run app.py
```

Open `http://localhost:8501`. You can also paste the key into the app's
password field instead of creating `.env`; the value is retained only in the
active Streamlit session.

Using [`uv`](https://docs.astral.sh/uv/) is shorter:

```bash
uv sync
cp .env.example .env
uv run streamlit run app.py
```

## Python examples

Install the project and export your key:

```bash
read -rsp "RapidAPI key: " RAPIDAPI_KEY
export RAPIDAPI_KEY
echo
```

Structured analysis:

```bash
python examples/analyze.py shelf.jpg
python examples/analyze.py shelf.jpg --output shelf-analysis.json
```

Annotated image:

```bash
python examples/visualize.py shelf.jpg --output shelf-annotated.jpg
```

See [examples/curl.md](examples/curl.md) for equivalent cURL requests.

## Response fields

`POST /v1/analyze` returns one object per detected product. The example table
surfaces the most useful fields:

| Field | Meaning |
| --- | --- |
| `bbox_xyxy` | Product bounding box in source-image pixels |
| `detection_score` | Detector confidence |
| `final_classes.product_type` | Product category such as `energy_drink` |
| `final_classes.packaging_format` | Package shape such as `can` or `bottle` |
| `final_classes.packaging_material` | Material such as `metal`, `plastic`, or `glass` |
| `final_classes.storage_class` | Storage category such as `ambient_shelf_stable` |

The raw JSON response remains available in an expandable panel and can be
downloaded from the app. See the
[API documentation](https://docs.shelfaivision.com) for the full contract.

## Errors and limits

The UI gives specific guidance for:

- `401` — missing, invalid, or unsubscribed RapidAPI key;
- `429` — subscription or service quota reached;
- `503` — inference capacity temporarily busy;
- `504` — inference deadline exceeded;
- network and client-side timeout failures.

Images may be up to 25 MB. The service accepts JPEG, PNG, and WEBP. This
example deliberately does not retry POST requests automatically; decide when
to spend another request in your own workflow.

## Docker

```bash
docker build -t shelf-ai-vision-examples .
docker run --rm -p 8501:8501 \
  -e RAPIDAPI_KEY="$RAPIDAPI_KEY" \
  shelf-ai-vision-examples
```

Then open `http://localhost:8501`.

## Security and privacy

- Never commit `.env` or a RapidAPI key.
- The public examples contain no origin secrets or internal service tokens.
- The Streamlit app holds the uploaded image and manually entered key in
  process memory for the current session; it does not write either to disk.
- RapidAPI and Shelf AI Vision process API requests according to their
  respective terms and privacy policies.

For vulnerability reports, follow [SECURITY.md](SECURITY.md).

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
python -m compileall -q app.py src examples
```

Or run everything with:

```bash
make check
```

CI tests Python 3.10 and 3.13 without repository secrets. Contributions are
welcome; start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Links

- Product: https://shelfaivision.com
- API documentation: https://docs.shelfaivision.com
- RapidAPI listing: https://rapidapi.com/Erasable5040/api/shelf-ai-vision
- Issues: https://github.com/shelfaivision/shelf-ai-vision-examples/issues

## License

[MIT](LICENSE)
