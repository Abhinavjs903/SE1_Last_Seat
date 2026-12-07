PYTHON ?= python
DATA ?= ./data
OUT ?= ./out

.PHONY: run

run:
	$(PYTHON) part1.py "$(DATA)" "$(OUT)"
	$(PYTHON) part2.py "$(DATA)" "$(OUT)"
	$(PYTHON) part3.py "$(DATA)" "$(OUT)"
	$(PYTHON) part4.py "$(DATA)" "$(OUT)"
