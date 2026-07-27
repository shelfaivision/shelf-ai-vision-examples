.PHONY: check install lint run test

install:
	python -m pip install -e ".[dev]"

run:
	streamlit run app.py

lint:
	ruff check .

test:
	pytest

check: lint test
	python -m compileall -q app.py src examples
