# GHOSTLINE — developer tasks
# Data lives OUTSIDE the repo: STL_DATA_DIR (default ../stl-hackathon-2026-grid-starter)
STL_DATA_DIR ?= ../stl-hackathon-2026-grid-starter
export STL_DATA_DIR

.PHONY: help probe test leak-check derive calibrate preview timeline attack-casts playbook counter pack schematic ghost data web web-build web-preview

help:
	@echo "make probe      # smoke test on two Cloud9 series (needs data: scripts/fetch_data.sh c9)"
	@echo "make test       # pytest"
	@echo "make leak-check # verify no GRID data is staged/tracked"
	@echo "make derive     # Day-1 batch: 182-series ingest + rounds + setup casts -> .derive/"
	@echo "make calibrate  # Day-2 map calibration -> .derive/calibration.json"
	@echo "make preview    # Day-2 calibration overlay contact sheet -> .derive/mapimg/"
	@echo "make timeline   # Day-2 Ghost Round samples -> .derive/ghost_rounds/"
	@echo "make attack-casts # Day-5 attacker entry/clear casts -> .derive/attack_casts.jsonl.gz"
	@echo "make playbook   # Day-3 setup clusters -> .derive/playbook.json"
	@echo "make counter    # Day-5 counter-strat + Scout Cards -> .derive/counter.json"
	@echo "make pack       # aggregate packs + schematic footprints + ghost excerpts -> web/public/packs/"
	@echo "make schematic  # data-derived schematic map footprints -> web/public/packs/maps_geometry.json"
	@echo "make ghost      # bounded Ghost Round demo excerpts -> web/public/packs/ghost/"
	@echo "make web        # dev server for the web app (Day 6+)"
	@echo "make web-build  # npm install + production build (tsc + vite) -> web/dist/"
	@echo "make web-preview # serve the production build on :4173"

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

attack-casts:
	python3 -m pipeline.build_attack_casts --workers 4

playbook:
	python3 -m pipeline.playbook

counter:
	python3 -m pipeline.counter

pack:
	python3 -m pipeline.build_pack --out web/public/packs

data:
	python3 -m pipeline.build_derive --workers 8
	python3 -m pipeline.mapcal
	python3 -m pipeline.build_attack_casts --workers 4
	python3 -m pipeline.build_pack --out web/public/packs

schematic:
	python3 -m pipeline.schematic

ghost:
	python3 -m pipeline.ghost_samples --out web/public/packs

web:
	cd web && npm run dev

web-build:
	cd web && npm install && npm run build

web-preview:
	cd web && npm run preview
