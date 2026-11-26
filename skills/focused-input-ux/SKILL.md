---
name: focused-input-ux
description: A field-tested philosophy and self-check list for step-by-step input UIs — forms, wizards, onboarding, surveys, measurement / data-entry flows, multi-step configuration and confirmation pages. Read before building or changing any screen where a user enters, picks, measures or fills in values, even if the request is only "this input page is awkward", "simplify it", "make it more intuitive" or "make a wizard". 中文版见 references/zh.md。
---

# Focused Input UX

> Distilled from building an on-site kitchen measurement flow on iPhone (one hand holding a tape measure, eyes on the wall), then reused across every data-entry screen we ship.
> When a case is not covered below, reason from the ten principles. Chinese version: [references/zh.md](references/zh.md).

## 1. Principles (ten)

1. **Design for the real person in the real moment.** Where are they, what is in their hands, where are their eyes? Fewer things on screen, fewer taps, and one glance tells them what is being asked.
2. **Input records facts; decisions come later.** This step only captures "what is there / what the user wants". Anything a rule or a later step can decide (where it goes, how it is configured) must not be forced on the user now. Offer a "decide now" entry only when they insist — and default to "decide later".
3. **Ask one thing at a time.** The screen serves only the current field. Unrelated things **fade, not disappear**, so the user keeps a sense of place. The main picture is for showing, not for competing with input gestures.
4. **One scene from start to finish.** The whole flow uses the same canvas and the same input control; fields change by moving focus with animation — no page swaps, no second panel style. Editing later reopens the same view.
5. **Pictures speak, words support.** Act the question out on the picture (animate it). Options are icons with labels below. If a picture can say it, don't write it.
6. **The default is the answer.** Every field arrives pre-filled with the industry default — if it's right, just tap "OK". Values can only move within the real-world range for that thing; common values snap; few-option values lock to steps; the keyboard is only for the unusual. Compute anything computable. A default must never land somewhere obviously wrong.
7. **Filled values stay, but step aside.** Answered fields remain visible, greyed and moved aside; only the current field gets the accent colour and the centre. Anything answered "none" never shows up again.
8. **Follow trade conventions; simpler looks more professional.** Where the industry already has a standard drawing or practice, use it — don't invent. Draw only the simplest outline. No text over text, no lines through text.
9. **Always see the whole, always able to go back.** A step bar shows how many steps and which one; tap any step to jump. End with a confirmation page — tap one row to edit only that item, then return to the confirmation page instead of restarting. Reopening a finished record lands on the overview, not on question one. **The overview is a named node**: from any edit, the action row ("Back / OK") always carries a "Back to overview" button.
10. **Feedback in the hand.** Every tap has a sound or a light haptic; the most frequent action is the easiest to hit ("Back" sits right next to "OK").

## 2. Self-check before showing anyone

Go through this for every field / screen; fix anything that fails first:

1. Is anything on screen besides this field — other fields, options, unrelated labels?
2. Coming from the previous field, is it the same canvas and the same control? Is the change animated?
3. Is the question acted out on the picture? Is the camera / focus right?
4. If I touch nothing and tap "OK", is the result sensible? Does the default overlap anything?
5. Is the adjustable range the real-world range for this thing (not a generic 0–999)? Do common values snap?
6. Is there any number the user has to calculate that we could compute?
7. Are filled values still visible? Is the colour hierarchy right (grey = done, accent = current)?
8. Any text over text, lines through text? Readable in dark mode?
9. Can I go back one field? Can I edit a single item from the confirmation page and come straight back?

## 3. Working with the product owner

- **Nail one case completely first** (e.g. an L-shaped room), then generalise.
- Feedback usually arrives as direction ("more intuitive", "it blocks the view", "everything yields to the current step"). Derive the concrete design from the ten principles instead of asking about every detail.
- When feedback arrives as a burst of comments on screenshots, **log each one into the project's decisions doc first, then change and ship them together** — not one build per comment.
- Fix same-class problems you notice yourself (overlapping text, bad defaults) and mention them in one line.
- Share only the one or two key screenshots; describe animation and sequence in words.
- When a project produces a new cross-project rule, add it back here with a date.
