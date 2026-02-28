"""Trace ID generation for request correlation."""

import uuid


def generate_trace_id() -> str:
    """Generate a unique trace ID for request correlation."""
    return str(uuid.uuid4())
