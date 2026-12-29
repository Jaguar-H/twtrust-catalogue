from fictional_sdk import Assistant

writer = Assistant(model="fictional-chat", tools=["lookup_ticket"],
                   instructions="Look up the ticket and draft a reply.")
