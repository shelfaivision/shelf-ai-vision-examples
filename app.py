from __future__ import annotations

import hashlib
import json
import os
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from shelf_ai_vision_examples import (
    DEFAULT_BASE_URL,
    DEFAULT_RAPIDAPI_HOST,
    ShelfAIClient,
    ShelfAIError,
    VisualizationResult,
    prepare_image_payload,
)

RAPIDAPI_LISTING_URL = "https://rapidapi.com/Erasable5040/api/shelf-ai-vision"
DOCS_URL = "https://docs.shelfaivision.com"
SITE_URL = "https://shelfaivision.com"

load_dotenv()

st.set_page_config(
    page_title="Shelf AI Vision Explorer",
    page_icon="assets/logo.svg",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
      :root {
        --ink: #11140e;
        --paper: #f7f7f3;
        --surface: #ffffff;
        --line: #d9ddd3;
        --orange: #e65f2b;
        --orange-dark: #bd4418;
        --blue: #167ea3;
        --lime: #d6ff5c;
      }
      .stApp {
        background:
          linear-gradient(180deg, #eef7f8 0, var(--paper) 220px, var(--paper) 100%);
        color: var(--ink);
      }
      [data-testid="stHeader"] {
        background: transparent;
      }
      [data-testid="stSidebar"] {
        background: #10140f;
        border-right: 1px solid #272d25;
      }
      [data-testid="stSidebar"] * {
        color: #f4f0dc;
      }
      [data-testid="stSidebar"] input {
        color: #11140e;
      }
      [data-testid="stSidebar"] a {
        color: #9ee7ff;
      }
      [data-testid="stSidebar"] [data-testid="stLinkButton"] a {
        background: var(--lime);
        border-color: #b6da46;
        color: var(--ink);
        font-weight: 700;
      }
      [data-testid="stSidebar"] [data-testid="stLinkButton"] a:hover {
        background: #c9ef55;
        border-color: #9fbd3f;
        color: var(--ink);
      }
      .block-container {
        max-width: 1220px;
        padding-top: 2.4rem;
        padding-bottom: 3rem;
      }
      .brand-copy h1 {
        color: var(--ink);
        font-size: 2rem;
        letter-spacing: 0;
        line-height: 1.08;
        margin: 0;
      }
      .brand-copy p {
        color: #566052;
        font-size: 0.96rem;
        margin: 4px 0 0;
      }
      .section-label {
        color: #586255;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0;
        margin: 0 0 0.35rem;
        text-transform: uppercase;
      }
      .empty-output {
        align-items: center;
        background: #fff;
        border: 1px dashed #b8c0b4;
        border-radius: 8px;
        color: #61695e;
        display: flex;
        justify-content: center;
        min-height: 300px;
        padding: 2rem;
        text-align: center;
      }
      div[data-testid="stFileUploader"] section {
        background: #fff;
        border: 1px dashed #8f9a8b;
        border-radius: 8px;
        min-height: 148px;
      }
      div[data-testid="stButton"] button[kind="primary"] {
        background: var(--orange);
        border: 1px solid var(--orange-dark);
        border-radius: 6px;
        font-weight: 700;
        min-height: 42px;
      }
      div[data-testid="stButton"] button[kind="primary"]:hover {
        background: var(--orange-dark);
      }
      div[data-testid="stMetric"] {
        background: #fff;
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 0.75rem 0.9rem;
      }
      div[data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 8px;
        overflow: hidden;
      }
      .privacy-note {
        color: #687064;
        font-size: 0.82rem;
        margin-top: 0.35rem;
      }
      @media (max-width: 700px) {
        .block-container {
          padding-top: 1.3rem;
        }
        .brand-copy h1 {
          font-size: 1.55rem;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def result_key(uploaded_file: Any, mode: str, image_bytes: bytes) -> str:
    digest = hashlib.sha256(image_bytes).hexdigest()[:16]
    return f"{uploaded_file.name}:{uploaded_file.size}:{digest}:{mode}"


def detection_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    detections = payload.get("detections")
    if not isinstance(detections, list):
        return rows

    for item in detections:
        if not isinstance(item, dict):
            continue
        classes = item.get("final_classes")
        if not isinstance(classes, dict):
            classes = {}
        score = item.get("detection_score")
        rows.append(
            {
                "#": item.get("index"),
                "Confidence": round(float(score), 3) if isinstance(score, (int, float)) else None,
                "Product type": classes.get("product_type"),
                "Packaging": classes.get("packaging_format"),
                "Material": classes.get("packaging_material"),
                "Storage": classes.get("storage_class"),
            }
        )
    return rows


def show_api_error(error: ShelfAIError) -> None:
    if error.code == "forbidden_origin":
        title = "The API gateway could not reach the service"
        hint = "Retry later or report the request ID to Shelf AI Vision support."
    elif error.status_code in {401, 403} or error.code == "unauthorized":
        title = "RapidAPI rejected the key"
        hint = "Check the key and confirm that the account is subscribed to Shelf AI Vision."
    elif error.status_code == 429 or error.code == "rate_limited":
        title = "Request limit reached"
        hint = "Wait for the quota window to reset before sending another image."
        if error.retry_after:
            hint = f"{hint} Retry-After: {error.retry_after}."
    elif error.status_code == 503 or error.code in {"service_busy", "model_not_ready"}:
        title = "Inference capacity is busy"
        hint = "Wait briefly and retry. The example does not automatically spend another request."
    elif error.status_code == 504 or error.code in {"inference_timeout", "request_timeout"}:
        title = "The image took too long to process"
        hint = "Try a less crowded or smaller shelf image."
    elif error.code == "network_error":
        title = "Network request failed"
        hint = "Check connectivity and try again."
    else:
        title = "The API could not process this image"
        hint = "Check the request details below and try another image."

    st.error(f"**{title}.** {error}")
    st.caption(hint)
    if error.request_id:
        st.code(f"request_id: {error.request_id}", language=None)


def render_analysis(payload: dict[str, Any]) -> None:
    detections_count = payload.get("detections_count")
    image_size = payload.get("image_size")
    request_id = payload.get("request_id")

    metric_columns = st.columns(3)
    metric_columns[0].metric(
        "Products detected",
        detections_count if detections_count is not None else "—",
    )
    if isinstance(image_size, dict):
        dimensions = f"{image_size.get('width', '?')} × {image_size.get('height', '?')}"
    else:
        dimensions = "—"
    metric_columns[1].metric("Input dimensions", dimensions)
    metric_columns[2].metric("Request ID", str(request_id)[:12] if request_id else "—")

    rows = detection_rows(payload)
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("The request succeeded, but no products were returned.")

    with st.expander("Raw JSON response"):
        st.json(payload, expanded=False)
        st.download_button(
            "Download JSON",
            data=json.dumps(payload, indent=2, ensure_ascii=False),
            file_name="shelf-analysis.json",
            mime="application/json",
            width="stretch",
        )


def render_visualization(result: VisualizationResult) -> None:
    caption = (
        f"Annotated result · {result.detections_count} products"
        if result.detections_count is not None
        else "Annotated result"
    )
    st.image(result.data, caption=caption, width="stretch")

    metric_columns = st.columns(2)
    metric_columns[0].metric(
        "Products detected",
        result.detections_count if result.detections_count is not None else "—",
    )
    metric_columns[1].metric(
        "Request ID",
        result.request_id[:12] if result.request_id else "—",
    )

    extension = "png" if result.content_type == "image/png" else "jpg"
    st.download_button(
        "Download annotated image",
        data=result.data,
        file_name=f"shelf-annotated.{extension}",
        mime=result.content_type,
        width="stretch",
        type="primary",
    )


with st.sidebar:
    st.image("assets/logo.svg", width=56)
    st.subheader("API connection")
    environment_key = os.environ.get("RAPIDAPI_KEY", "").strip()
    entered_key = st.text_input(
        "RapidAPI key",
        type="password",
        placeholder="Loaded from env" if environment_key else "Paste your key",
        help="The key is kept in this Streamlit session and sent only to RapidAPI.",
    )
    api_key = entered_key.strip() or environment_key

    if api_key:
        st.success("API key ready")
    else:
        st.info("Add a RapidAPI key to run an analysis.")

    st.link_button("Get API access", RAPIDAPI_LISTING_URL, width="stretch")
    st.divider()
    st.markdown(f"[API documentation]({DOCS_URL})")
    st.markdown(f"[Product website]({SITE_URL})")
    st.caption("No images or keys are written to disk by this example app.")

logo_column, title_column = st.columns([1, 11])
with logo_column:
    st.image("assets/logo.svg", width=52)
with title_column:
    st.markdown(
        """
        <div class="brand-copy">
          <h1>Shelf AI Vision Explorer</h1>
          <p>
            Send one retail shelf image and inspect structured detections
            or an annotated result.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown('<p class="section-label">Request</p>', unsafe_allow_html=True)
mode = st.segmented_control(
    "Response type",
    options=["Visualize image", "Analyze JSON"],
    default="Visualize image",
    label_visibility="collapsed",
)

uploaded_file = st.file_uploader(
    "Shelf image",
    type=["jpg", "jpeg", "png", "webp"],
    help="JPEG, PNG, or WEBP up to 25 MB.",
)
st.markdown(
    '<p class="privacy-note">The app keeps the selected image in memory for this session only.</p>',
    unsafe_allow_html=True,
)

uploaded_bytes = uploaded_file.getvalue() if uploaded_file else None
current_key = (
    result_key(uploaded_file, mode, uploaded_bytes)
    if uploaded_file and mode and uploaded_bytes
    else None
)
if st.session_state.get("result_key") != current_key:
    st.session_state.pop("result", None)
    st.session_state.pop("result_kind", None)
    st.session_state["result_key"] = current_key

run_clicked = st.button(
    "Run visualization" if mode == "Visualize image" else "Run analysis",
    type="primary",
    disabled=not uploaded_file or not api_key,
    width="content",
)

if run_clicked and uploaded_file and mode and uploaded_bytes:
    st.session_state.pop("result", None)
    st.session_state.pop("result_kind", None)
    try:
        image = prepare_image_payload(
            uploaded_bytes,
            uploaded_file.name,
            uploaded_file.type,
        )
        with st.spinner("Processing shelf image…"), ShelfAIClient(
            api_key,
            base_url=os.environ.get("SHELF_AI_RAPIDAPI_BASE_URL", DEFAULT_BASE_URL),
            rapidapi_host=os.environ.get(
                "SHELF_AI_RAPIDAPI_HOST",
                DEFAULT_RAPIDAPI_HOST,
            ),
        ) as client:
            if mode == "Visualize image":
                st.session_state["result"] = client.visualize(image)
                st.session_state["result_kind"] = "visualize"
            else:
                st.session_state["result"] = client.analyze(image)
                st.session_state["result_kind"] = "analyze"
    except ValueError as error:
        st.error(str(error))
    except ShelfAIError as error:
        show_api_error(error)

preview_column, output_column = st.columns(2, gap="large")
with preview_column:
    st.markdown('<p class="section-label">Input image</p>', unsafe_allow_html=True)
    if uploaded_file and uploaded_bytes:
        st.image(uploaded_bytes, caption=uploaded_file.name, width="stretch")
    else:
        st.markdown(
            '<div class="empty-output">Upload a retail shelf image to begin.</div>',
            unsafe_allow_html=True,
        )

with output_column:
    st.markdown('<p class="section-label">API result</p>', unsafe_allow_html=True)
    result = st.session_state.get("result")
    result_kind = st.session_state.get("result_kind")
    if result_kind == "visualize" and isinstance(result, VisualizationResult):
        render_visualization(result)
    elif result_kind == "analyze" and isinstance(result, dict):
        render_analysis(result)
    else:
        st.markdown(
            (
                '<div class="empty-output">'
                "The annotated image or JSON response will appear here."
                "</div>"
            ),
            unsafe_allow_html=True,
        )
