"""YAML configuration loader."""

import yaml


def load_yaml(path: str) -> dict:
    """Load a YAML file and return its contents as a dictionary."""
    with open(path, "r") as f:
        return yaml.safe_load(f)
