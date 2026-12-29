from agents import Agent

class SupportAgent(Agent):
    """Answers delivery questions using shipment records."""

    def __init__(self):
        super().__init__(name="Delivery support", model="fictional-chat",
                         instructions="Return a delivery update using shipment records.")
