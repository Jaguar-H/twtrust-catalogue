class UserAgent:
    """Parses a browser identification string."""

    def family(self, header):
        return header.split("/")[0]
