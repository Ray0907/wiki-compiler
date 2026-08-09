---
name: good-taste
description: Design-engineering taste for building and reviewing user interfaces — motion timing, easing curves, spring physics, interaction states, feedback, and the invisible details that separate shipped-looking UI from crafted UI. Use when writing or reviewing front-end code that animates, transitions, responds to hover/focus/press, or when asked to "make this feel better", "polish this", "add animation", or "why does this feel janky".
license: MIT
---

# Good Taste

Taste is not decoration. It is a set of defaults you can defend, applied consistently,
plus the judgment to know when a rule stops paying for itself.

This skill encodes the working defaults of the interaction-design craft community
(see `references/sources.md` for who says what). It is written so an agent can apply
it without a human in the loop: every rule has a number, a direction, or a test.

## The one-paragraph version

Motion exists to explain a state change, never to announce itself. Entrances
decelerate, exits accelerate, exits are faster than entrances. Anything the user
can grab gets a spring; anything discrete gets a duration. Only `transform`,
`opacity`, `filter` and `clip-path` are animated. Every interactive element has a
designed hover, focus-visible, active, disabled, loading and error state. Every
input gets a visible response inside 100ms. `prefers-reduced-motion` is honored
in the same commit that adds the motion, not later.

## How to use this skill

**Building UI** — read `references/motion.md` before writing the first transition.
Pull concrete curves from `references/easings.md`. If you are about to hand-roll a
carousel, dock, morphing dialog, animated counter or text effect, check
`references/libraries.md` first — the good version already exists and is copy-in.

**Reviewing UI** — run `references/checklist.md` top to bottom. It is ordered by how
often each item is wrong in real code. Report findings as
`file:line — rule violated — the fix`, not as vibes.

**Arguing about UI** — `references/principles.md` is the judgment layer: interruptibility,
momentum, origin, Fitts's law, optical alignment, state completeness. Cite the
principle by name so the disagreement has a surface.

## Non-negotiables

These are the rules to enforce without asking. Everything else is a default you may
override with a stated reason.

1. **Never animate layout properties.** `width`, `height`, `top`, `left`, `margin`,
   `padding` trigger layout on every frame. Use `transform` and `opacity`. For size
   changes use `scale` (with a counter-scaled child if the content must not distort)
   or a layout-projection tool such as Motion's `layout` prop.
2. **Never use `linear` for anything that starts and stops.** `linear` belongs to
   continuous motion only — spinners, marquees, progress fills.
3. **Never ship motion without `prefers-reduced-motion`.** Reduced motion means:
   drop translation, parallax, scale and rotation; keep opacity or go instant. It
   does *not* mean removing feedback.
4. **Never remove a focus ring without replacing it.** `outline: none` alone is a
   defect. Use `:focus-visible` so keyboard users get the ring and mouse users don't.
5. **Never block input during a transition.** If a menu is opening, clicking outside
   must close it mid-flight. See "Interruptibility" in `references/principles.md`.
6. **Never let motion be the only carrier of information.** A shake means nothing
   to a screen reader; pair it with text and the right ARIA state.

## Default timings

Reach for these before inventing a number. Full reasoning in `references/motion.md`.

| What is moving | Duration | Easing |
| --- | --- | --- |
| Hover / press / color / micro-feedback | 80–150ms | `ease-out` or none |
| Tooltip, dropdown, popover, small reveal | 150–250ms | `cubic-bezier(0.16, 1, 0.3, 1)` |
| Modal, sheet, drawer, large surface | 250–400ms | `cubic-bezier(0.16, 1, 0.3, 1)` |
| Exit of any of the above | 0.7–0.8× the enter | `cubic-bezier(0.7, 0, 0.84, 0)` |
| Page / route transition | 300–500ms | `cubic-bezier(0.65, 0, 0.35, 1)` |
| Anything the user drags, throws or flings | spring | `visualDuration` 0.2–0.4, `bounce` 0–0.25 |

If a transition needs to exceed 500ms to read correctly, the problem is usually the
distance travelled or the number of things moving at once — not the duration.

## The taste test

Before calling UI work done, answer these four out loud:

- **Does it survive being poked?** Click it fast, twice, mid-animation. Drag and
  release instantly. Tab into it and out. Nothing should stutter, double-fire, or
  strand itself in a half state.
- **Does it point at where it came from?** A menu opening from a button grows from
  that button's edge, not from the center of the screen.
- **Would you notice it if it were removed?** If the answer is no, the motion is
  costing frames and attention for nothing. Delete it.
- **Is every state drawn?** Empty, loading, partial, error, success, disabled,
  offline. The happy path is the easy quarter of the work.

## References

- `references/principles.md` — the judgment layer, named principles with tests
- `references/motion.md` — timing, easing selection, springs, staggering, performance
- `references/easings.md` — the full easings.net cubic-bezier lookup table
- `references/libraries.md` — Motion, motion-primitives, React Bits: when and how
- `references/checklist.md` — the review pass, ordered by defect frequency
- `references/sources.md` — provenance, and what each source is authoritative for
