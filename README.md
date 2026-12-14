# Email Auto Labels And Filters

Organizes any mailbox into labels with two filter rules per sender (domain and name), applied to old mail too.

![license](https://img.shields.io/badge/license-MIT-green) ![language](https://img.shields.io/badge/language-EN-orange) ![format](https://img.shields.io/badge/format-Agent%20Skill%20(SKILL.md)-blue) ![secrets](https://img.shields.io/badge/secrets-gitleaks%20scanned-brightgreen)

## What this is

An **Agent Skill**: a `SKILL.md` file with instructions, plus helper files (`references/`, `scripts/`, `assets/`). It follows the open [Agent Skills](https://agentskills.io) format, so it works with any AI agent or LLM, not one vendor. The agent loads it only when your request matches. The skill's instructions are written in English; the agent answers in your language.

## Features

- Audits your mailbox first (read-only), then proposes a label plan you can change before anything happens.
- One label per person or company you've emailed with at least twice, with two rules each: one on the sender domain/address, one on the sender name.
- Applies the rules to old mail too, and new mail skips the inbox.
- Works with Gmail (Apps Script or filter import), Outlook / Microsoft 365 and IMAP.

## Example prompts

Just ask in plain language, in any language. For example:

> Organize my Gmail inbox

> Create labels and filters for all my clients

> My Outlook is a mess, sort it into folders by sender

> Fix my email rules, half of them don't work anymore

## What you get

A reviewed label plan, the filter rules (or an Apps Script / import file), and a check that old and new mail land in the right place.

## Install

**Any coding agent** (Claude Code, OpenAI Codex, Gemini CLI, Cursor, GitHub Copilot, Windsurf and more), one command:

```bash
npx skills add ahmadabushaar/email-auto-labels-and-filters-Skill
```

**Manually:** clone this repo into your agent's skills folder, for example:

```bash
git clone https://github.com/ahmadabushaar/email-auto-labels-and-filters-Skill.git ~/.claude/skills/email-organizer   # Claude Code
git clone https://github.com/ahmadabushaar/email-auto-labels-and-filters-Skill.git .agents/skills/email-organizer     # Codex and other agents (project folder)
```

**Claude.ai / Claude Desktop:** download this repo as ZIP and upload it under *Settings → Capabilities → Skills*.

**Any chat LLM** (ChatGPT, Gemini, Mistral, local models): paste `SKILL.md` into the system prompt or custom instructions, and attach the files from `references/` when the instructions point to them.

## Before you run it

This skill includes scripts in `scripts/`. Read them before use, like any code you download. See [SECURITY.md](SECURITY.md).

## License

MIT.

<div dir="rtl">

## بالعربي

بترتب إيميلك: لكل شخص أو شركة label وقاعدتين، وبتطبقهن على الإيميلات القديمة كمان. بتشتغل مع Gmail وOutlook وIMAP.

هاي سكل (Agent Skill) بتشتغل مع أي وكيل ذكاء اصطناعي أو أي LLM، مو بس Claude. ركّبها بأمر واحد: `npx skills add ahmadabushaar/email-auto-labels-and-filters-Skill`، أو انسخ محتوى `SKILL.md` كتعليمات للموديل اللي بتستعملو.

</div>

---

Made by [@ahmadabushaar](https://github.com/ahmadabushaar). More skills: see my profile.
