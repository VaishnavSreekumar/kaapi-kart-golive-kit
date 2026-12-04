.PHONY: install test clean-data points report all

install:
	pip install -r requirements.txt
	pip install -e .
	python -m playwright install chromium

test:
	python -m kaapi test

clean-data:
	python -m kaapi clean-data

points:
	python -m kaapi points

report:
	python -m kaapi report

all:
	python -m kaapi all
