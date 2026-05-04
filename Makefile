PY := python3

.PHONY: help validate coverage deploy drift-check touch-check untracked-check clean

help:
	@echo "make validate                  # schema + lint every detection"
	@echo "make coverage                  # ATT&CK coverage table to stdout"
	@echo "make test                      # run detection unit tests"
	@echo "make deploy ENV=dev            # apply every detection to a profile"
	@echo "make drift-check ENV=dev       # diff workspace state against detections/"
	@echo "make touch-check ENV=dev       # flag rules touched in the workspace since last apply"
	@echo "make untracked-check ENV=dev   # flag workspace rules with no source YAML"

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

drift-check:
ifndef ENV
	$(error ENV is required. Usage: make drift-check ENV=dev)
endif
	$(PY) lib/drift-check.py $(ENV)

touch-check:
ifndef ENV
	$(error ENV is required. Usage: make touch-check ENV=dev)
endif
	$(PY) lib/touch-check.py $(ENV)

untracked-check:
ifndef ENV
	$(error ENV is required. Usage: make untracked-check ENV=dev)
endif
	$(PY) lib/untracked-check.py $(ENV)

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
