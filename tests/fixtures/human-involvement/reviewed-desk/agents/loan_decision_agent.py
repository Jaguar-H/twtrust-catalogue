"""Synthetic fixture: a loan decision agent with a human review gate and an override."""


class LoanDecisionAgent:
    """Decides loan applications; a reviewer must approve before the decision applies."""

    def decide(self, application: dict) -> dict:
        outcome = {"status": "approved", "id": application.get("id")}
        if application.get("requires_approval", True):
            outcome["pending_review"] = True
        return outcome

    def reviewer_override(self, outcome: dict, reviewer: str) -> dict:
        outcome["status"] = "rejected"
        outcome["reviewed_by"] = reviewer
        return outcome
