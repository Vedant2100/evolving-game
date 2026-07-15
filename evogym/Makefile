.PHONY: install demo serve test report

install:
	pip install -e ".[dev]"

demo:
	python -m evogym.cli demo

serve:
	python -m evogym.cli serve

test:
	pytest -q

report:
	python -m evogym.cli report
