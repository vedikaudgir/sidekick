"""Load and validate Sidekick configuration."""

from dataclasses import dataclass
from pathlib import Path
import tomllib


DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "configs" / "default.toml"
)


@dataclass(frozen=True)
class Settings:
    """Validated settings used by the application."""

    project_name: str
    random_seed: int


def load_settings(config_path: Path | None = None) -> Settings:
    """Load settings from a TOML file, defaulting to the project config."""
    path = config_path or DEFAULT_CONFIG_PATH
    with path.open("rb") as config_file:
        config = tomllib.load(config_file)

    project = config.get("project")
    development = config.get("development")
    if not isinstance(project, dict) or not isinstance(development, dict):
        raise ValueError("Configuration must define [project] and [development].")

    project_name = project.get("name")
    random_seed = development.get("random_seed")
    if not isinstance(project_name, str) or not project_name.strip():
        raise ValueError("Configuration project.name must be a non-empty string.")
    if type(random_seed) is not int:
        raise ValueError("Configuration development.random_seed must be an integer.")

    return Settings(project_name=project_name, random_seed=random_seed)
