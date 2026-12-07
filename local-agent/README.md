# IntelliSys AI Local Agent

Secure, localhost-only Python system telemetry agent for **IntelliSys AI**.

## Quick Start
```bash
cd local-agent
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python agent.py
```

## Security Guarantees
- Binds/posts only to `http://127.0.0.1:8000` by default.
- Requires `X-Agent-Token` pairing authentication.
- Never accepts arbitrary shell commands or executes uploaded files.
- Protects essential OS processes and clearly reports unavailable hardware sensors as `null`.
