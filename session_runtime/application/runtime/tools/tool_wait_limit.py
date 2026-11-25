# How long the tool calls of ONE message may wait in total, a follow-up of a query that is still running included (ADR-011). The action executor and the
# fast flow's tool caller use this one number (the old code had two copies and a test that kept them equal).
TOOL_WAIT_SECONDS = 60
