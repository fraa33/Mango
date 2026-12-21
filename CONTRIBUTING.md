# Contributing

## Setup
```powershell
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt pytest
```

## Run and test
```powershell
.venv/Scripts/python.exe main.py
.venv/Scripts/python.exe -m pytest -q
```

## Conventions
- Read AGENTS.md, TOKEN_EFFICIENCY.md, PROJECT_STATE.md, TASKS.md and DECISIONS.md first.
- One logical change per commit; imperative messages.
- Record user-visible changes in CHANGELOG.md and PROJECT_STATE.md.
- Native Windows interactions: do not mark untested ones as verified.