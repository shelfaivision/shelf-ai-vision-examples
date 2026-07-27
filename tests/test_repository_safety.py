from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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
    ignored_parts = {".git", ".pytest_cache", ".ruff_cache", ".venv", "__pycache__"}
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.suffix in TEXT_SUFFIXES
        and not ignored_parts.intersection(path.parts)
        and path != Path(__file__)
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
