.PHONY: check lint

check:
	python3 scripts/validate.py

lint:
	python3 -m py_compile scripts/*.py
	ruff check scripts
	npx --yes markdownlint-cli2 "**/*.md"
	npx --yes prettier@3 --check "**/*.{json,yml,yaml}"
