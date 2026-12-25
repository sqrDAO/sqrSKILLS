# Archived skills

Retired skills, kept for reference. `npx skills add` does not offer them: each prompt is
named `SKILL.archived.md` instead of `SKILL.md`. Copies already installed keep working but
get no updates.

| Skill | Archived | Why | Use instead |
|-------|----------|-----|-------------|
| [telegram-group-summary](./telegram-group-summary/) | 2026-12-25 | It finds no messages on a live OpenClaw bot: OpenClaw keeps its own transcripts, and its polling takes the updates this script would read | On [YouAI](https://tryyouai.me), the built-in daily summaries (Channels, Telegram, "Group summaries") |
| [luma-calendar](./luma-calendar/) | 2026-12-25 | Luma now has its own MCP server, which covers more and works with any account; the API key this skill needs requires Luma Plus | [Luma's MCP server](https://help.luma.com/p/mcp) |

To bring one back, move its folder to the repo root, rename `SKILL.archived.md` to
`SKILL.md`, and add it to the lists in the main README. See "Archiving a Skill" in
[AGENTS.md](../AGENTS.md).
