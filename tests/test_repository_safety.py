from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = Path(__file__).resolve()
TEXT_SUFFIXES = {
    "",
    ".css",
    ".html",
    ".md",
    ".py",
    ".sh",
    ".svg",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}


def repository_text_files() -> list[Path]:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout.split(b"\0")
    tracked_paths = (
        ROOT / raw_path.decode("utf-8", errors="surrogateescape")
        for raw_path in tracked
        if raw_path
    )

    return [
        path
        for path in tracked_paths
        if path.is_file()
        and path.suffix in TEXT_SUFFIXES
        and path != THIS_FILE
    ]


def test_origin_and_internal_secret_names_are_absent() -> None:
    forbidden = (
        "X-RapidAPI-Proxy-Secret",
        "X-Shelf-AI-Internal-Token",
        "SHELF_AI_PUBLIC_API_KEYS",
        "SHELF_AI_INTERNAL_TOKEN",
    )

    findings: list[str] = []
    for path in repository_text_files():
        text = path.read_text(encoding="utf-8")
        for value in forbidden:
            if value in text:
                findings.append(f"{path.relative_to(ROOT)}: {value}")

    assert not findings, "\n".join(findings)


def test_no_hardcoded_rapidapi_key() -> None:
    assignment = re.compile(
        r"""RAPIDAPI_KEY\s*=\s*["']?(?P<value>[A-Za-z0-9_-]{12,})["']?""",
    )
    findings: list[str] = []
    for path in repository_text_files():
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = assignment.search(line)
            if match:
                findings.append(
                    f"{path.relative_to(ROOT)}:{line_number}: {match.group('value')[:4]}…"
                )

    assert not findings, "\n".join(findings)


def test_local_env_files_are_not_tracked() -> None:
    tracked = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()

    assert ".env" not in tracked
    assert all(not name.endswith(".env") for name in tracked)
    assert ".env.example" in tracked or (ROOT / ".env.example").exists()


def test_public_links_use_https() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "https://shelfaivision.com" in readme
    assert "https://docs.shelfaivision.com" in readme
    assert "https://rapidapi.com/Erasable5040/api/shelf-ai-vision" in readme


def test_readme_documents_nested_class_fields_and_live_demo() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "https://shelfaivision.com/#try-demo" in readme
    assert "assets/sample-shelf-visualize-full.png" in readme
    assert "`final_classes.product_type`" in readme
    assert "`final_classes.packaging_format`" in readme
    assert "`final_classes.packaging_material`" in readme
    assert "`final_classes.storage_class`" in readme
