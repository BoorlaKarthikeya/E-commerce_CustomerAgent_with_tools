"""Convert structured response dict to display string."""


def response_to_display(response) -> str:
    """Convert response (dict or str) to Markdown for display and saving."""
    if isinstance(response, dict):
        summary = (response.get("summary") or response.get("message") or "").strip()
        details = (response.get("details") or "").strip()
        next_steps = (response.get("next_steps") or "").strip()
        parts = []
        if summary:
            parts.append(f"### {summary}")
        if details:
            parts.append(details)
        if next_steps:
            parts.append(f"**Next steps:** {next_steps}")
        return "\n\n".join(parts) if parts else str(response)
    return str(response)
