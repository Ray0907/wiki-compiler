# Good Taste — agent instructions

Portable entry point for agents that read `AGENTS.md` (Codex, Cursor, Jules, Copilot,
Windsurf, Zed, Aider, and anything else following the convention). Claude Code and
Claude.ai load `SKILL.md` in this directory instead; both describe the same skill.

**Applies when** you are writing or reviewing front-end code that animates,
transitions, or responds to hover / focus / press — or when asked to "polish this",
"make it feel better", "add animation", or "why does this feel janky".

Everything below is self-contained. The `references/` files carry the detail; load
them when the task warrants it.

---

## Hard rules — enforce without asking

1. **Never animate layout properties** (`width`, `height`, `top`, `left`, `margin`,
   `padding`, `border-width`, `font-size`). They trigger layout every frame. Use
   `transform` and `opacity`; for size use `scale`, layout projection (Motion's
   `layout` prop), or `grid-template-rows: 0fr → 1fr`.
2. **Never use `linear`** for anything that starts and stops. It belongs to spinners,
   marquees and progress fills only.
3. **Never ship motion without `prefers-reduced-motion`**, in the same change. Reduced
   motion removes translation, parallax, scale and rotation — it does not remove
   feedback.
4. **Never `outline: none`** without a `:focus-visible` replacement at ≥3:1 contrast.
5. **Never block input during a transition.** Mid-flight, the user can change their
   mind, and the interface must respond from its current position.
6. **Never make motion the only carrier of information.** Pair it with text and the
   correct ARIA state.

## Default timings

| What is moving | Duration | Easing |
| --- | --- | --- |
| Hover / press / color | 80–150ms | `ease-out` |
| Tooltip, dropdown, popover | 150–250ms | `cubic-bezier(0.16, 1, 0.3, 1)` |
| Modal, sheet, drawer | 250–400ms | `cubic-bezier(0.16, 1, 0.3, 1)` |
| Page / route transition | 300–500ms | `cubic-bezier(0.65, 0, 0.35, 1)` |
| Any exit | 0.7–0.8× its enter | `cubic-bezier(0.7, 0, 0.84, 0)` |
| Dragged / thrown / flung | spring | `visualDuration` 0.2–0.4, `bounce` 0–0.25 |

Direction rules: **enter with ease-out, exit with ease-in, move A→B with ease-in-out.**
Avoid the CSS keyword `ease` — it eases both ends and reads mushy. Stagger lists at
20–60ms per item, capped at ~400ms total, and never stagger content the user came to
read.

Curve values live in `references/easings.md`; the full easings.net table is there.

## Springs

Spring when the motion is gesture-driven or interruptible. Duration + curve when it is
discrete and deterministic. In Motion:

```js
{ type: "spring", visualDuration: 0.3, bounce: 0.15 }   // most product UI
{ type: "spring", visualDuration: 0.2, bounce: 0 }      // menus, tooltips
{ type: "spring", stiffness: 400, damping: 30, mass: 1 } // physics, absorbs velocity
```

`bounce` 0 is mechanical, 0.1–0.2 is the safe default, >0.4 is toy-like. Never put
bounce on `opacity` — overshoot clamps and hitches.

## Six principles to cite by name

1. **Interruptibility** — an animation in flight is a suggestion. Take new input from
   the current position, not the target.
2. **Momentum** — release velocity belongs to the object. A hard flick travels further.
3. **Origin** — surfaces grow from their trigger. Cover the trigger; if you can't tell
   what opened the surface, the origin isn't communicated.
4. **Response inside 100ms** — acknowledge locally and immediately, reconcile after.
5. **Context as input** — direction of change, pointer position, keyboard vs mouse,
   available space. Two different contexts should not produce identical motion.
6. **Draw every state** — default, hover, focus-visible, active, selected, disabled,
   loading, empty, partial, error, success, offline. The happy path is a quarter of
   the work.

Full set with tests: `references/principles.md`.

## Reviewing

Run `references/checklist.md` top to bottom — it is ordered by defect frequency.
Report as `file:line — rule — the fix`. Do not report taste opinions without a rule.

The four questions before calling UI work done:

- Does it survive being poked? (fast double-click, mid-animation click-away, tab in and out)
- Does it point at where it came from?
- Would you notice if it were removed? If not, delete it.
- Is every state drawn?

## Component libraries

`references/libraries.md` covers Motion (`motion.dev`), motion-primitives
(`motion-primitives.com`) and React Bits (`reactbits.dev`) — what each is for, and the
adoption checklist for copying a component in.

One rule up front: **product chrome and marketing surfaces have opposite budgets.**
If one user will see it more than about ten times, the animation budget collapses to
press feedback and state transitions. Decorative effects — cursors, spotlights, border
trails, scramble text, animated backgrounds — belong on landing pages, not dashboards.

## Files

| File | Contents |
| --- | --- |
| `references/principles.md` | 12 named principles, each with a test |
| `references/motion.md` | Duration bands, easing selection, springs, stagger, performance, reduced motion |
| `references/easings.md` | Full easings.net cubic-bezier table + tokens |
| `references/libraries.md` | Motion / motion-primitives / React Bits, and when not to use them |
| `references/checklist.md` | Review pass ordered by defect frequency |
| `references/sources.md` | Provenance — what each source is authoritative for |
