.PHONY: check test lint

export PYTHONDONTWRITEBYTECODE = 1

# Everything a pull request needs to pass. Python 3 standard library only.
check: test lint

test:
	python3 -m unittest discover -s tests

lint:
	python3 scripts/check_templates.py
