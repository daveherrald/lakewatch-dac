PY := python3

.PHONY: help validate coverage deploy clean

help:
	@echo "make validate           # schema + lint every detection"
	@echo "make coverage           # ATT&CK coverage table to stdout"
	@echo "make test               # run detection unit tests"
	@echo "make deploy ENV=dev     # apply every detection to a profile"

validate:
	$(PY) lib/validate-detection.py detections/

coverage:
	$(PY) lib/render-mitre-coverage.py

test:
	$(PY) tests/run-tests.py

deploy:
ifndef ENV
	$(error ENV is required. Usage: make deploy ENV=dev)
endif
	./lib/apply-env.sh $(ENV)

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
