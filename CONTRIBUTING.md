# Contributing

Small, focused improvements are welcome: clearer examples, stronger tests,
better error messages, and compatibility fixes.

## Local setup

```bash
git clone https://github.com/shelfaivision/shelf-ai-vision-examples.git
cd shelf-ai-vision-examples
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run the local checks before opening a pull request:

```bash
ruff check .
pytest
python -m compileall -q app.py src examples
```

## Pull requests

- Keep changes limited to one clear concern.
- Add or update tests when behavior changes.
- Do not commit API keys, `.env`, shelf images you cannot redistribute, or
  generated API outputs containing private customer data.
- Keep examples on the public RapidAPI contract. Do not add origin-only or
  internal infrastructure headers.
- Describe the user-visible effect and verification performed.

By contributing, you agree that your contribution is licensed under the MIT
License.
