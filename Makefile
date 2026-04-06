.PHONY: sync run task test

sync:
	uv sync --all-extras

run:
	uv run python main.py

task:
	@if [ -z "$(TASKS)" ]; then echo "usage: make task TASKS='t01 t03'"; exit 1; fi
	uv run python main.py $(TASKS)

test:
	uv run pytest tests/ -v
