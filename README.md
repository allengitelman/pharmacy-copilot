# Pharmacy Copilot

`Pharmacy Copilot` is a simple demo app for helping a pharmacy decide:

- what NDC to buy
- which supplier to buy from
- which payer/plan mix looks strongest
- where margin is leaking

This version uses demo CSV files plus a simple rules engine.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install fastapi pydantic uvicorn setuptools wheel
python3 -m uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000`.

## Main Files

```text
app/
  core/engine.py
  data_connectors/csv_loader.py
  models/schemas.py
  main.py
static/
  index.html
  styles.css
  app.js
data_samples/
  formulary.csv
  reimbursements.csv
  supplier_quotes.csv
  pharmacy_volume.csv
```
