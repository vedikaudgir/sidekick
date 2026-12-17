"""Minimal application entry point."""

from sidekick.config import load_settings


def main() -> None:
    """Load project settings and report that the foundation is ready."""
    settings = load_settings()
    print(f"{settings.project_name} foundation is ready.")
