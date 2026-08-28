"""Small shared helpers for the Olist Commerce Intelligence project."""

from pathlib import Path


def project_root() -> Path:
    """Return the project root whether code runs from the root or a subfolder."""
    current = Path.cwd()
    return current if (current / "data").exists() else current.parent


def format_brl(value: float) -> str:
    """Format a value as Brazilian real for dashboard display."""
    return f"R$ {value:,.2f}"

