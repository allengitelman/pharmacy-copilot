from __future__ import annotations

from collections import defaultdict

from app.models.schemas import (
    FormularyEntry,
    PortfolioSummary,
    Recommendation,
    ReimbursementEntry,
    SupplierQuote,
    VolumeEntry,
)


class RecommendationEngine:
    def __init__(
        self,
        formulary: list[FormularyEntry],
        reimbursements: list[ReimbursementEntry],
        supplier_quotes: list[SupplierQuote],
        volumes: list[VolumeEntry],
    ) -> None:
        self.formulary_index = {(row.payer, row.plan, row.ndc11): row for row in formulary}
        self.reimbursement_index = {(row.payer, row.plan, row.ndc11): row for row in reimbursements}
        self.quote_index: dict[str, list[SupplierQuote]] = defaultdict(list)
        for quote in supplier_quotes:
            self.quote_index[quote.ndc11].append(quote)
        self.volumes = volumes

    def available_filters(self) -> dict[str, list[str]]:
        return {
            "payers": sorted({row.payer for row in self.volumes}),
            "plans": sorted({row.plan for row in self.volumes}),
            "ndcs": sorted({row.ndc11 for row in self.volumes}),
        }

    def recommend(
        self,
        payer: str | None = None,
        plan: str | None = None,
        ndc11: str | None = None,
    ) -> list[Recommendation]:
        recommendations: list[Recommendation] = []

        for volume in self.volumes:
            if payer and volume.payer != payer:
                continue
            if plan and volume.plan != plan:
                continue
            if ndc11 and volume.ndc11 != ndc11:
                continue

            reimbursement = self.reimbursement_index.get((volume.payer, volume.plan, volume.ndc11))
            quotes = self.quote_index.get(volume.ndc11, [])
            formulary = self.formulary_index.get((volume.payer, volume.plan, volume.ndc11))
            if not reimbursement or not quotes:
                continue

            sorted_quotes = sorted(quotes, key=lambda row: row.acquisition_cost)
            best_quote = sorted_quotes[0]
            current_quote = next(
                (quote for quote in quotes if quote.supplier_name == volume.current_supplier),
                best_quote,
            )

            reimbursement_total = reimbursement.total_reimbursement
            best_margin = round(reimbursement_total - best_quote.acquisition_cost, 2)
            current_margin = round(reimbursement_total - current_quote.acquisition_cost, 2)
            annual_margin = round(best_margin * volume.rx_count, 2)
            upside = round((best_margin - current_margin) * volume.rx_count, 2)

            notes: list[str] = []
            if formulary:
                notes.append(f"Formulary status: {formulary.status}")
                if formulary.prior_auth_required:
                    notes.append("Prior authorization required")
                if formulary.step_therapy_required:
                    notes.append("Step therapy required")
            else:
                notes.append("No formulary entry matched")

            if volume.current_supplier and volume.current_supplier != best_quote.supplier_name:
                notes.append(f"Current supplier: {volume.current_supplier}")

            recommendations.append(
                Recommendation(
                    payer=volume.payer,
                    plan=volume.plan,
                    ndc11=volume.ndc11,
                    drug_name=formulary.drug_name if formulary else None,
                    formulary_status=formulary.status if formulary else None,
                    preferred_supplier=best_quote.supplier_name,
                    supplier_type=best_quote.supplier_type,
                    reimbursement_per_rx=round(reimbursement_total, 2),
                    acquisition_cost_per_rx=round(best_quote.acquisition_cost, 2),
                    estimated_margin_per_rx=best_margin,
                    annual_rx_count=volume.rx_count,
                    annual_margin=annual_margin,
                    upside_vs_current_supplier=upside,
                    notes=notes,
                )
            )

        return sorted(
            recommendations,
            key=lambda row: (row.upside_vs_current_supplier, row.annual_margin),
            reverse=True,
        )

    def summarize_recommendations(self, recommendations: list[Recommendation]) -> PortfolioSummary:
        total_rxs = sum(item.annual_rx_count for item in recommendations)
        total_margin = round(sum(item.annual_margin for item in recommendations), 2)

        payer_buckets: dict[str, float] = defaultdict(float)
        for item in recommendations:
            payer_buckets[f"{item.payer} / {item.plan}"] += item.annual_margin

        top_payers = sorted(
            (
                {"payer_plan": payer_plan, "annual_margin": round(value, 2)}
                for payer_plan, value in payer_buckets.items()
            ),
            key=lambda row: float(row["annual_margin"]),
            reverse=True,
        )[:5]

        top_opportunities = [
            {
                "payer": item.payer,
                "plan": item.plan,
                "ndc11": item.ndc11,
                "preferred_supplier": item.preferred_supplier,
                "upside_vs_current_supplier": item.upside_vs_current_supplier,
            }
            for item in recommendations[:5]
        ]

        return PortfolioSummary(
            total_rxs=total_rxs,
            total_estimated_margin=total_margin,
            top_margin_payers=top_payers,
            top_margin_opportunities=top_opportunities,
        )

    def summarize_portfolio(self) -> PortfolioSummary:
        return self.summarize_recommendations(self.recommend())
