"""Tests for package imports and default configuration."""

import importlib
import unittest

from sidekick.config import Settings, load_settings


class ProjectFoundationTests(unittest.TestCase):
    """Verify the initial package and configuration foundation."""

    def test_architecture_packages_import(self) -> None:
        package_names = (
            "sidekick",
            "sidekick.intelligence",
            "sidekick.perception",
            "sidekick.planning",
            "sidekick.execution",
            "sidekick.verification",
            "sidekick.learning",
            "sidekick.monitoring",
            "sidekick.interface",
            "sidekick.interface.components",
            "sidekick.execution.controller",
            "sidekick.execution.demo_executor",
        )
        for package_name in package_names:
            with self.subTest(package=package_name):
                importlib.import_module(package_name)

    def test_default_settings_load(self) -> None:
        self.assertEqual(
            load_settings(),
            Settings(project_name="Sidekick", random_seed=42),
        )


if __name__ == "__main__":
    unittest.main()
