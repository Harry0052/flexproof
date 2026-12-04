.PHONY: build verify demo
build:
	PYTHONPATH=src python3 scripts/build_site.py --base /
	python3 scripts/source_zip.py

verify: build
	PYTHONPATH=src python3 -m unittest discover -s tests -v
	node --check demo/app.js

demo: build
	python3 -m http.server --bind 127.0.0.1 --directory dist 8000
