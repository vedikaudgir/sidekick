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
    always_on_top: bool = True
    global_shortcut: str = "ctrl+shift+space"


def load_settings(config_path: Path | None = None) -> Settings:
    """Load settings from a TOML file, defaulting to the project config."""
    path = config_path or DEFAULT_CONFIG_PATH
    with path.open("rb") as config_file:
        config = tomllib.load(config_file)

    project = config.get("project")
    development = config.get("development")
    interface = config.get("interface", {})
    if not isinstance(project, dict) or not isinstance(development, dict):
        raise ValueError("Configuration must define [project] and [development].")
    if not isinstance(interface, dict):
        raise ValueError("Configuration [interface] must be a table.")

    project_name = project.get("name")
    random_seed = development.get("random_seed")
    always_on_top = interface.get("always_on_top", True)
    global_shortcut = interface.get("global_shortcut", "ctrl+shift+space")
    if not isinstance(project_name, str) or not project_name.strip():
        raise ValueError("Configuration project.name must be a non-empty string.")
    if type(random_seed) is not int:
        raise ValueError("Configuration development.random_seed must be an integer.")
    if type(always_on_top) is not bool:
        raise ValueError("Configuration interface.always_on_top must be a boolean.")
    if not isinstance(global_shortcut, str) or not global_shortcut.strip():
        raise ValueError(
            "Configuration interface.global_shortcut must be a non-empty string."
        )

    return Settings(
        project_name=project_name,
        random_seed=random_seed,
        always_on_top=always_on_top,
        global_shortcut=global_shortcut.strip(),
    )
