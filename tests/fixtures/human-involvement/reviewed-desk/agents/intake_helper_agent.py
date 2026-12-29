"""Synthetic fixture: an assistive agent that only fills blank form fields for a person."""


class IntakeHelperAgent:
    """Suggests values for blank fields; a person edits them. It decides nothing."""

    def suggest(self, form: dict) -> dict:
        return {key: value or "to be confirmed" for key, value in form.items()}
