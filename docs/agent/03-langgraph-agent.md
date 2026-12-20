# 03. LangGraph Agent

The agent is in `src/agents/agent.py`.

## Tool calling
```python
llm = ChatAnthropic(model="claude-haiku-5-5", max_tokens=2048)
llm_with_tools = llm.bind_tools(tools)
```
Claude **asks** for a tool. Python **runs** it. The result goes back to Claude as a `ToolMessage`, matched to the request by `tool_call_id`.

## Graph
```text
START -> model -> asked for a tool? -- yes -> tools -> back to model
                          |
                          no -> END
```

| Part | Role |
|---|---|
| `AgentState` | Message history plus `search_count` |
| `call_model` | Adds the system prompt and calls Claude |
| `run_tools` | Runs tools, handles tool errors and enforces the search limit |
| `should_continue` | Loops or stops |

## Guardrails
| Guardrail | Enforced by |
|---|---|
| Maximum of 3 searches per question | **Python code** (failed searches count) |
| 0.4 second pause before each tool call | Python code (within one run) |
| Maximum of 50 graph steps | `recursion_limit`; the run raises an error if reached |
| Use only retrieved abstracts and cite PMIDs | System prompt only |
| Say when evidence is not enough | System prompt only |
| No diagnosis or treatment advice | System prompt only |
| Report other populations separately | System prompt only |

Prompt rules guide the model but do not guarantee its behavior.

## Run it
```bash
python src/agents/agent.py
```
Requires `ANTHROPIC_API_KEY` in `src/agents/.env`. The command-line question is set in the `__main__` block of `agent.py`.
