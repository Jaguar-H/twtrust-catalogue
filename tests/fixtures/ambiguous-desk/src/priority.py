class PriorityAgent:
    """Marks overdue tickets for review."""

    def run(self, hours):
        return hours > 48
