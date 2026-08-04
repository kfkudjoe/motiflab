.PHONY: smoke test doctor install

install:
	python3 -m pip install -e ".[dev]"

test:
	python3 -m pytest tests/ -q

doctor:
	motiflab doctor

smoke:
	./scripts/smoke.sh
