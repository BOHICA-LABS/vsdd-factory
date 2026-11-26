---
name: fsk
description: Round-9 forked-skill probe; forks one researcher agent and nothing else.
---

Fork the researcher now, exactly once:

Call the Agent tool with subagent_type "p9:researcher", description "fsk
probe", and prompt exactly:

  Do what your agent definition says, step by step.

After the agent finishes, reply with the agent's final message and nothing
else.
