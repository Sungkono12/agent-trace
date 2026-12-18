---
title: My agent got stuck in a login loop. Traces showed me why.
published: false
tags: sentrychallenge, ai, agents, observability
---
*This is a submission for the Sentry Agent Tracing Challenge.*

## What I built
An autonomous opportunity-hunting agent with a strict no-capital rule, plus a small reproduction of its worst production failure: a login-verification retry loop, instrumented with gen_ai.chat and tool.call spans carrying token-usage attributes.

## What the traces showed
The buggy run repeats the identical failing verify_login span 12 times. Every loop re-sends a similar prompt, so token attributes make the waste undeniable: the buggy run burns several times the tokens of the fixed run for zero progress. From outside it looked busy. In the waterfall it is obviously stuck.

## The fix
Two rules, now permanent: never repeat a failed method unchanged, and draft-and-pivot. The code hashes each tool error into a signature; after two identical failures a circuit_breaker span fires, the blocked task is parked as a prepared draft, and the agent immediately scans the next opportunity.

## Demo
Repo link and run instructions are in the README. Local mode prints span JSON with no account; with a Sentry DSN the same runs appear as agent.run_buggy and agent.run_fixed transactions.

[SCREENSHOT: buggy waterfall] [SCREENSHOT: fixed waterfall]

AI disclosure: AI assisted with code and writing; the failure story is from our real agent operations.
