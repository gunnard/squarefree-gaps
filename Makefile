BUILD_DIR := engine/build
BIN := $(BUILD_DIR)/sqfgap

.PHONY: build selftest oracle crossvalidate campaign-test verify test bench campaign-status clean

build:
	cmake -S engine -B $(BUILD_DIR) -DCMAKE_BUILD_TYPE=Release
	cmake --build $(BUILD_DIR) -j

selftest: build
	$(BIN) selftest

oracle:
	python3 -m unittest tests.test_oracle -v

crossvalidate: build
	python3 tests/cross_validate.py

campaign-test: build
	python3 -m unittest tests.test_campaign -v

# Reproduce Qgap(1..13) from OEIS A051681 (one ~163s scan + tiny scans).
verify: build
	python3 tests/verify_known_table.py --through 13

test: selftest oracle crossvalidate campaign-test

bench: build
	$(BIN) bench --start 1000000000000 --end 1002000000000 --min-length 14 --engine 1

campaign-status:
	python3 scripts/campaign.py --status

clean:
	rm -rf $(BUILD_DIR)
