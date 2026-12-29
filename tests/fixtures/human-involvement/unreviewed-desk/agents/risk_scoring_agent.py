"""Synthetic fixture: a risk scoring agent that rejects automatically, with no review gate."""


class RiskScoringAgent:
    """Scores applicants and rejects high scores straight away."""

    def score(self, applicant: dict) -> dict:
        risk_score = applicant.get("income_ratio", 0) * 100
        status = "rejected" if risk_score > 70 else "approved"
        return {"risk_score": risk_score, "status": status}
