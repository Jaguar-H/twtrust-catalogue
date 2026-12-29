class EscalationAgent:
    """Flags unresolved tickets for supervisor review."""

    def run(self, ticket: dict) -> bool:
        return ticket["reopened"] and ticket["priority"] == "high"
