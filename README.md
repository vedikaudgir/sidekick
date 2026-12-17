# Sidekick

Sidekick is an intelligent desktop automation agent, initially targeting
macOS on Apple Silicon. It is intended to understand natural-language
instructions, observe the computer with the user's permission, plan and
execute tasks, verify outcomes, and recover when an operation does not
succeed. It is not intended to be a thin LLM wrapper or a macro recorder.

## Project status

The first interface milestone adds a floating desktop widget, task lifecycle
management, and an explicitly simulated execution backend. The demo backend
does not control applications or devices. No machine-learning models,
computer-control engine, or background observation have been implemented.

## Architecture

The `sidekick` package is organized around independently maintainable
components:

| Package | Responsibility |
| --- | --- |
| `intelligence` | Intent classification, entity extraction, and confidence |
| `perception` | Application, window, accessible UI, and screen observation |
| `planning` | Task decomposition, dependency graphs, and scheduling |
| `execution` | Platform-isolated accessibility, keyboard, and mouse control |
| `verification` | Preconditions and postconditions |
| `learning` | Execution data collection, training, and evaluation |
| `monitoring` | Experiment tracking |
| `interface` | Future desktop interface |

Supporting directories hold configuration, tests, datasets, experiments, and
generated model artifacts. Platform-specific computer interaction will remain
isolated from the platform-independent command-understanding and planning
components.

## Development roadmap

1. **ML foundation:** create a labeled command dataset, establish preprocessing
   and train/validation/test splits, compare baseline classifiers, evaluate
   them with standard metrics, and record reproducible experiments.
2. **Command understanding:** add entity extraction, confidence estimates, and
   structured representations; test on unseen commands.
3. **Environment perception:** inspect running applications, active windows,
   accessible UI elements, and explicitly requested screenshots.
4. **Task planning:** decompose commands, represent dependencies, schedule
   tasks, and define retry and recovery policies.
5. **Computer execution:** add native macOS and accessibility operations,
   followed by keyboard, mouse, and carefully scoped visual interaction.
6. **Verification and learning:** verify preconditions and outcomes, record
   execution trajectories with permission, and evaluate learning approaches.
7. **Desktop application:** build the PySide6 interface for input, progress,
   logs, monitoring, and cancellation.

Development should proceed one phase at a time; future dependencies will be
added only when their components are introduced.

## Privacy and permissions

Sidekick must not silently collect user activity or screenshots. Observation
and computer-control features must be explicit, permission-aware, and
transparent to the user. Data collection and generated artifacts are excluded
from Git by default; review `.gitignore` before intentionally versioning any
such files.

## Setup

Python 3.12 or newer and PySide6 are required. On macOS or Windows, create
and activate a virtual environment from the project root.

macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The `always_on_top` setting can be changed in `configs/default.toml` or from
the widget's settings menu.

## Run and test

Launch the desktop widget:

```bash
python -m sidekick
```

Run the test suite:

```bash
python -m unittest discover -s tests
```

Tests that create widgets use Qt's offscreen platform when no display is
available.
