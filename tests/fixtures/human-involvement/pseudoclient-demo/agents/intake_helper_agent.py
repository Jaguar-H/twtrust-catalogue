class IntakeHelperAgent:
    """Suggests values for blank fields; a person edits them."""

    def suggest(self, form: dict) -> dict:
        return {key: value or "to be confirmed" for key, value in form.items()}
