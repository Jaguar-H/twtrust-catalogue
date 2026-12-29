struct ArchiveAgent {
    model: String,
    instructions: String,
}

fn archive() -> ArchiveAgent {
    ArchiveAgent {
        model: "fictional-chat".into(),
        instructions: "Summarize closed tickets".into(),
    }
}
