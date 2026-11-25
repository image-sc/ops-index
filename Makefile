.PHONY: check clean lint test harvest observe site dist

check:
	@command -v uv >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/"; exit 1; }

clean:
	rm -rf build dist

lint: check
	uv run ruff check src tests
	uv run ruff format --check src tests

test: check
	uv run pytest

# Re-run every adapter. Needs network access, and the harvest group for the
# toolkits that are introspected.
harvest: check
	uv run --group harvest opsindex harvest

observe: check
	uv run --group harvest opsindex observe

site: check
	uv run --group site opsindex build

dist: site
	rm -rf dist && cp -r build/html dist
