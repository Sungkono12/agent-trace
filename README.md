# Agent Trace Circuit Breaker
Reproduces an autonomous agent stuck in a login-verification loop and the fix (error-signature circuit breaker + draft-and-pivot), emitting gen_ai.chat / tool.call spans with token attributes.
Run: `python3 agent_trace.py` (local JSON, no account). With a free Sentry DSN: `pip install sentry-sdk && SENTRY_DSN=... python3 agent_trace.py`. Tests: `python3 -m pytest -q` or run test functions directly.
