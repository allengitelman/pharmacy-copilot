from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.engine import RecommendationEngine
from app.data_connectors.csv_loader import load_demo_data

BASE_DIR = Path(__file__).resolve().parent.parent

formulary, reimbursements, supplier_quotes, volumes = load_demo_data(BASE_DIR)
engine = RecommendationEngine(formulary, reimbursements, supplier_quotes, volumes)

app = FastAPI(
    title="Pharmacy Copilot",
    version="0.1.0",
    description="Pharmacy sourcing and reimbursement recommendation API.",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/recommendations")
def recommendations(
    payer: str | None = Query(default=None),
    plan: str | None = Query(default=None),
    ndc11: str | None = Query(default=None),
):
    return engine.recommend(payer=payer, plan=plan, ndc11=ndc11)


@app.get("/portfolio/summary")
def portfolio_summary():
    return engine.summarize_portfolio()


@app.get("/dashboard/data")
def dashboard_data(
    payer: str | None = Query(default=None),
    plan: str | None = Query(default=None),
    ndc11: str | None = Query(default=None),
):
    recommendations = engine.recommend(payer=payer, plan=plan, ndc11=ndc11)
    summary = engine.summarize_recommendations(recommendations)

    lead_story = None
    if recommendations:
        top = recommendations[0]
        lead_story = {
            "headline": f"Buy {top.drug_name or top.ndc11} from {top.preferred_supplier}",
            "body": (
                f"This looks like the best move right now. "
                f"Estimated margin is ${top.estimated_margin_per_rx:.2f} per fill "
                f"and yearly upside is ${top.upside_vs_current_supplier:.2f}."
            ),
        }

    return {
        "filters": engine.available_filters(),
        "summary": summary.model_dump(),
        "lead_story": lead_story,
        "recommendations": [item.model_dump() for item in recommendations],
    }
