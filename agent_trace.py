"""Agent Trace Circuit Breaker.

Reproduces a real autonomous-agent failure (identical login retries burning
tokens) and the fix, emitting Sentry/OTel-style span JSON locally. If
SENTRY_DSN is set and sentry_sdk is installed, the same runs are sent as
transactions. No account or network is needed for the local demo.
"""
import hashlib, json, os, time
from dataclasses import dataclass, field

@dataclass
class Span:
    name: str; op: str; start: float; duration_ms: float
    attributes: dict = field(default_factory=dict); status: str = "ok"
    def as_dict(self): return {"name": self.name, "op": self.op,
        "duration_ms": round(self.duration_ms, 1), "status": self.status,
        "attributes": self.attributes}

class Tracer:
    def __init__(self, run_name): self.run_name, self.spans = run_name, []
    def span(self, name, op, ms, **attrs):
        s = Span(name, op, time.time(), ms, attrs,
                 "error" if attrs.get("ok") is False else "ok")
        self.spans.append(s); return s
    def report(self):
        tokens = sum(s.attributes.get("gen_ai.usage.total_tokens", 0) for s in self.spans)
        return {"transaction": self.run_name, "spans": [s.as_dict() for s in self.spans],
                "total_tokens": tokens,
                "total_ms": round(sum(s.duration_ms for s in self.spans), 1)}

def error_signature(tool, error):
    return hashlib.sha256(f"{tool}:{error}".encode()).hexdigest()[:12]

def run_agent(fixed: bool, max_steps: int = 12):
    """Simulated agent hitting a login-verification wall every step."""
    tr = Tracer("agent.run_fixed" if fixed else "agent.run_buggy")
    seen = {}
    for step in range(1, max_steps + 1):
        tr.span("chat completion", "gen_ai.chat", 900,
                **{"gen_ai.usage.total_tokens": 1120, "step": step})
        sig = error_signature("verify_login", "new_location_wall")
        tr.span("verify_login", "tool.call", 1400, ok=False, step=step,
                error_signature=sig)
        seen[sig] = seen.get(sig, 0) + 1
        if fixed and seen[sig] >= 2:
            tr.span("circuit_breaker", "agent.guard", 5, signature=sig,
                    action="draft_and_pivot")
            tr.span("scan_next_opportunity", "tool.call", 650, ok=True,
                    **{"gen_ai.usage.total_tokens": 0})
            break
    return tr.report()

def main():
    buggy, fixed = run_agent(False), run_agent(True)
    out = {"buggy": buggy, "fixed": fixed,
           "token_waste_ratio": round(buggy["total_tokens"] / fixed["total_tokens"], 2)}
    print(json.dumps(out, indent=2))
    dsn = os.environ.get("SENTRY_DSN")
    if dsn:
        try:
            import sentry_sdk
            sentry_sdk.init(dsn=dsn, traces_sample_rate=1.0)
            for run in (buggy, fixed):
                with sentry_sdk.start_transaction(op="agent.run", name=run["transaction"]):
                    for s in run["spans"]:
                        with sentry_sdk.start_span(op=s["op"], description=s["name"]) as sp:
                            for k, v in s["attributes"].items(): sp.set_data(k, v)
            sentry_sdk.flush(timeout=5)
            print("Sent both transactions to Sentry.")
        except ImportError:
            print("SENTRY_DSN set but sentry_sdk not installed: pip install sentry-sdk")

if __name__ == "__main__":
    main()
