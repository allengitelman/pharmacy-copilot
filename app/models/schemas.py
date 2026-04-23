from __future__ import annotations

from pydantic import BaseModel, Field


class FormularyEntry(BaseModel):
    payer: str
    plan: str
    ndc11: str
    drug_name: str
    status: str
    tier: str | None = None
    prior_auth_required: bool = False
    step_therapy_required: bool = False
    quantity_limit: str | None = None


class ReimbursementEntry(BaseModel):
    payer: str
    plan: str
    ndc11: str
    estimated_reimbursement: float = Field(ge=0)
    dispensing_fee: float = Field(default=0, ge=0)
    observed_claims: int = Field(default=0, ge=0)

    @property
    def total_reimbursement(self) -> float:
        return round(self.estimated_reimbursement + self.dispensing_fee, 4)


class SupplierQuote(BaseModel):
    supplier_name: str
    supplier_type: str
    ndc11: str
    acquisition_cost: float = Field(ge=0)
    min_order_qty: int = Field(default=1, ge=1)
    updated_at: str


class VolumeEntry(BaseModel):
    payer: str
    plan: str
    ndc11: str
    rx_count: int = Field(ge=0)
    annual_units: int = Field(default=0, ge=0)
    current_supplier: str | None = None


class Recommendation(BaseModel):
    payer: str
    plan: str
    ndc11: str
    drug_name: str | None = None
    formulary_status: str | None = None
    preferred_supplier: str
    supplier_type: str
    reimbursement_per_rx: float
    acquisition_cost_per_rx: float
    estimated_margin_per_rx: float
    annual_rx_count: int
    annual_margin: float
    upside_vs_current_supplier: float
    notes: list[str]


class PortfolioSummary(BaseModel):
    total_rxs: int
    total_estimated_margin: float
    top_margin_payers: list[dict[str, str | float]]
    top_margin_opportunities: list[dict[str, str | float]]
