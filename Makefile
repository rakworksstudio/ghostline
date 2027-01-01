# GHOSTLINE — developer tasks
# Data lives OUTSIDE the repo: STL_DATA_DIR (default ../stl-hackathon-2026-grid-starter)
STL_DATA_DIR ?= ../stl-hackathon-2026-grid-starter
export STL_DATA_DIR

.PHONY: help probe test leak-check derive calibrate preview timeline data web

help:
	@echo "make probe      # smoke test on two Cloud9 series (needs data: scripts/fetch_data.sh c9)"
	@echo "make test       # pytest"
	@echo "make leak-check # verify no GRID data is staged/tracked"
	@echo "make derive     # Day-1 batch: 182-series ingest + rounds + setup casts -> .derive/"
	@echo "make calibrate  # Day-2 map calibration -> .derive/calibration.json"
	@echo "make preview    # Day-2 calibration overlay contact sheet -> .derive/mapimg/"
	@echo "make timeline   # Day-2 Ghost Round samples -> .derive/ghost_rounds/"
	@echo "make data       # Day-3+ web packs (build_pack.py not built yet)"
	@echo "make web        # dev server for the web app (Day 6+)"

probe:
	python3 pipeline/probe_rounds.py 2972936 2819690

test:
	python3 -m pytest -q pipeline/tests

leak-check:
	scripts/check_no_data_leak.sh && echo "clean: no GRID data staged"

derive:
	python3 -m pipeline.build_derive --workers 8

calibrate:
	python3 -m pipeline.mapcal

preview:
	python3 -m pipeline.preview_map

timeline:
	python3 -m pipeline.timeline --sample 12

data:
	@test -f pipeline/build_pack.py || (echo "pipeline/build_pack.py not built yet (Day 3-5)"; exit 1)
	python3 -m pipeline.build_pack --data "$(STL_DATA_DIR)" --out web/public/packs

web:
	cd web && npm run dev
