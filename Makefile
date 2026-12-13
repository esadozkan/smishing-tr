.PHONY: install scrape all test demo berturk

install:
	pip install -r requirements.txt

scrape:
	python run.py scrape

all:
	python run.py all

test:
	python -m pytest -q tests

demo:
	python app.py

berturk:
	python run.py berturk
