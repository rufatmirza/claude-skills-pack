---
name: grill-me
description: Grill the user about a plan, feature, product, design or idea before any work starts, one round of questions at a time, each with a recommended answer, until no decision is left to guess. Use when the user says /grill-me, "grill me", "interview me", "ask me everything first", "what do you need to decide", "don't guess, ask", or hands over a one-line request for something non-trivial and asks to be questioned first. Not for small fixes.
---

# Grill me

A one-line request leaves dozens of decisions open, and an agent fills each gap with a silent guess. This skill turns those guesses into questions before anything is built.

Adapted from Matt Pocock's `grilling` skill (github.com/mattpocock/skills, MIT).

## The design tree

Map the request as a **tree of decisions**: every decision has the decisions that hang off it. "Pause a subscription" has billing, the already packed order and the pause length under it, and each of those has more.

The **frontier** is every decision whose parent decisions are already settled: what can be asked now without guessing at answers not heard yet.

## Rounds

1. Ask the whole frontier in one round. A question that depends on another open question in the same round waits for a later round.
2. Each question gets your **recommended answer**, worded so "yes" accepts it.
3. Ask every round in the AskUserQuestion picker, not as a numbered list in chat. Up to 4 questions a call, 2 to 4 options each, recommended option first and marked "(Recommended)". More than 4: several picker calls in a row. Answers that are typed (a handle, an email) go through the picker's Other field. Use multiSelect when answers stack.
4. Wait for the answers. Recompute the frontier and ask the next round.

Keep each question to one or two lines. No intro, no recap of earlier rounds.

## Facts are yours, decisions are the user's

Never ask something you can look up: the code, the files, the project's notes, the web. When a frontier question needs a fact, send a subagent to find it and ask the rest of the round meanwhile. Only questions that depend on that fact wait.

Questions that can't be settled by talking (what a screen or an object should look like) go to concepts: show a few visual options to pick from, then carry the pick back into the tree.

## Done

The session is done when the frontier is empty: every branch visited, nothing silently assumed. Then show one table of every decision (decision, answer) and ask the user to confirm. Build nothing until they do.

If the user says "enough" or "just pick", stop asking and use your recommended answers for the rest, listing them in the same table.
