# Shortcuts (Linux/macOS, or Windows with make installed). Plain commands are in the README.
.PHONY: install run test dashboard pdf

install:
	python -m pip install -r requirements.txt

run:
	python run_pipeline.py

test:
	python -m pytest -q

dashboard:
	streamlit run dashboard/app.py

pdf:
	python docs/build_pdf.py
