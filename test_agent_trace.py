from agent_trace import run_agent, error_signature

def test_buggy_burns_more_tokens():
    assert run_agent(False)["total_tokens"] > run_agent(True)["total_tokens"] * 3

def test_fixed_trips_circuit_breaker():
    names = [s["name"] for s in run_agent(True)["spans"]]
    assert "circuit_breaker" in names and "scan_next_opportunity" in names

def test_signature_stable_and_specific():
    assert error_signature("a", "x") == error_signature("a", "x")
    assert error_signature("a", "x") != error_signature("a", "y")
