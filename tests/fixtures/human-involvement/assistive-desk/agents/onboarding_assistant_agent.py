"""Synthetic fixture: an onboarding assistant that reads documents and fills blank fields."""


class OnboardingAssistantAgent:
    """Reads uploaded text and proposes field values for a person to review."""

    def extract_fields(self, document_text: str) -> dict:
        return {"name": document_text.split("\n")[0].strip()}
