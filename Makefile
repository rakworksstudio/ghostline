# GHOSTLINE — developer tasks
# Data lives OUTSIDE the repo: STL_DATA_DIR (default ../stl-hackathon-2026-grid-starter)
STL_DATA_DIR ?= ../stl-hackathon-2026-grid-starter
export STL_DATA_DIR

.PHONY: help probe test leak-check data web

help:
	@echo "make probe      # smoke test on two Cloud9 series (needs data: scripts/fetch_data.sh c9)"
	@echo "make test       # pytest"
	@echo "make leak-check # verify no GRID data is staged/tracked"
	@echo "make data       # full pipeline -> web/public/packs (Day 1+)"
	@echo "make web        # dev server for the web app (Day 6+)"

probe:
	python3 pipeline/probe_rounds.py 2972936 2819690

test:
	python3 -m pytest -q pipeline/tests

leak-check:
	scripts/check_no_data_leak.sh && echo "clean: no GRID data staged"

data:
	@test -f pipeline/build_pack.py || (echo "pipeline/build_pack.py not built yet (Day 1)"; exit 1)
	python3 -m pipeline.build_pack --data "$(STL_DATA_DIR)" --out web/public/packs

web:
	cd web && npm run dev
