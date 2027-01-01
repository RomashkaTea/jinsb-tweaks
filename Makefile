.PHONY: build check clean

build:
	@python3 scripts/build_source.py

check:
	@python3 scripts/build_source.py --check

clean:
	@rm -rf docs
