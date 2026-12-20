.PHONY: setup data db api web test all
setup:; pip install -r requirements.txt && cd frontend && npm install
data:; python scripts/generate_data.py && python database/data_dictionary.py
db:; python database/build_db.py
api:; uvicorn backend.app.main:app --reload --port 8000
web:; cd frontend && npm run dev
test:; python -m pytest tests -q
all: data db test
