---
name: wait-what
description: The user did not understand the last answer. Say it again, short and in plain words. Use when the user types /wait-what, "wait what", "what?", "I don't get it", "what does that mean", "explain simpler".
---

# Wait, what?

The last message did not land. Say it again, better.

Adapted from Matt Pocock's `wait-what` skill (github.com/mattpocock/skills, MIT).

- Start with one line of context: what we were doing and where we are.
- Then the point itself, in a few short sentences of plain, simple words. No jargon. If a term can't be avoided, explain it in a few words the first time.
- Use the same name for the same thing every time. Use the words the project and the user already use, not new ones.
- Show it if a small table, list or before and after makes it clearer.
- End with what the user needs to do or decide, if anything.
- Don't apologise, don't repeat the old message, don't add new information nobody asked for.
