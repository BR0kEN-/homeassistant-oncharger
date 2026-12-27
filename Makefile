PYTHON ?= python3.14
BIN := .venv/bin
SRC := custom_components/oncharger

.PHONY: check format lint pyright pylint

check: format lint pyright pylint

format: .venv/.installed
	$(BIN)/ruff format --check $(SRC)

lint: .venv/.installed
	$(BIN)/ruff check $(SRC)

pyright: .venv/.installed
	$(BIN)/pyright --pythonpath $(BIN)/python $(SRC)

pylint: .venv/.installed
	$(BIN)/pylint $(SRC)

.venv/.installed: requirements-dev.txt
	$(PYTHON) -m venv .venv
	$(BIN)/python -m pip install -r $<
	touch $@
