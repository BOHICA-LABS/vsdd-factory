---
name: research
description: "Research a topic with cited sources and save a dated report."
argument-hint: "<domain or general or market> <topic>"
disable-model-invocation: true
context: fork
agent: vsdd-factory:researcher
---

Method: `research` (`methods/research.md`), or `market-intel` (`methods/market-intel.md`) when the first word is `market`; your Method section gives the plugin directory.
Topic: $ARGUMENTS
Read `.factory/factory.toml` in your working directory first. If it is not there, write nothing and reply only: blocked: this is not the root of a factory project. Run /vsdd-factory:setup, or start Claude Code in the project's root.
The first word of the topic line is the kind of report: `domain`, `general` (your method's `technical`) or `market`. Any other first word belongs to the topic, and the kind is `general`. No topic: write nothing and reply only: blocked: no topic. The command is /vsdd-factory:research <domain or general or market> <topic>.
Read your method's file and follow it. You were given no result schema, no earlier report and no collected inputs: your method says what to do then. Write the report to the research directory, and end your reply as your Result section says when no schema was given, with a summary of at most five lines.
If the `SUPERSEDED` list is not empty, make this the last line of your reply, word for word: To delete a report this one replaces, ask for it in this session or run in a terminal: vsdd retire '<path>'
