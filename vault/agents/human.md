---
tags: [agent]
agent: human
lanes: ["❓ Questions", "👤 Human Review", "✅ Done"]
---
# 👤 Human

![[human.svg|128]]

**Role:** writes the spec, answers the Builder's questions (on Telegram or in the note), and gives the final approval.

- **❓ Questions**: reply on Telegram, or type answers in `## Questions & Answers` and tick `- [x] answered`.
- **👤 Human Review**: read the PR + review, then drag the card to **✅ Done** (or back to **🔨 Building**). The dispatcher notices the drag (`board.py sync`) and records it in the thread and git log.
