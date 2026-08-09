# Principles

The judgment layer. Each principle has a name (cite it), a claim, and a test you can
run against real code or a real build.

Primary lineage: Rauno Freiberg's *Invisible Details of Interaction Design* and the
*Devouring Details* course, plus the Interface Craft library and Invisible Details.
See `sources.md`.

---

## 1. Interruptibility

**Claim.** An animation in flight is a suggestion, not a commitment. The user must
be able to change their mind at any frame, and the interface must take the new
input from wherever it currently is — not from where the animation was headed.

This is the single most common failure in otherwise polished UI. A menu that ignores
clicks for 300ms while it opens feels broken in a way users cannot name.

**Test.** Open a menu and click outside before it finishes. Start a drawer's exit
and drag it back. Hover on and off a card faster than the transition duration.
Nothing should queue, snap, or wait its turn.

**Fix.** Springs are interruptible by construction — they absorb the current position
and velocity. Duration-based tweens usually restart from a hard-coded origin. If you
must use a tween, animate from the *current computed value*, not from a literal.

---

## 2. Momentum

**Claim.** When the user moves something with a pointer or finger, the velocity at
release belongs to the object. A card flicked hard should travel further than a card
nudged. Dropping to a fixed 300ms ease-out throws that information away.

**Test.** Flick a draggable element hard, then gently. If both settle identically, the
momentum is being discarded.

**Fix.** Use a spring and let the gesture library hand off velocity (Motion does this
automatically when a drag ends into a spring transition). Reserve durations for state
changes the user did not physically drive.

---

## 3. Origin

**Claim.** Things come from somewhere. A popover triggered by a button should scale
and fade from that button's edge; a modal opened from a row in a table should feel
connected to that row. Motion that ignores origin reads as decoration.

**Test.** Cover the trigger. Can you still tell what opened the surface? If yes, the
origin is not being communicated.

**Fix.** Set `transform-origin` to the side nearest the trigger (Radix and similar
primitives expose this as a CSS variable, e.g. `--radix-popover-content-transform-origin`).
Pair a small `scale` (0.95 → 1) with the fade; pure opacity has no origin. For
element-to-element continuity, use shared-layout projection (Motion's `layoutId`).

---

## 4. Response inside 100ms

**Claim.** Below roughly 100ms, cause and effect feel fused. Above it, the user starts
to wonder whether the click registered. This budget covers the *acknowledgement*, not
the completion — the press state, the ripple, the spinner appearing.

**Test.** Throttle the network and the CPU. Click. Time the first visible pixel change.

**Fix.** Acknowledge locally and immediately, then reconcile. Optimistic UI is a taste
decision before it is an architecture one. For anything that may take longer than
~1s, show progress; below ~300ms show nothing at all rather than a spinner that
flashes (a spinner that appears and vanishes reads as a bug).

---

## 5. Fitts's law

**Claim.** Time to acquire a target grows with distance and shrinks with size. Screen
edges and corners are effectively infinite in depth — the pointer stops there for
free.

**Test.** Measure the *hit* area, not the *painted* area. Anything below 44×44 CSS px
on touch, or ~24×24 with generous padding on pointer, is a miss waiting to happen.

**Fix.** Expand hit areas with padding or a pseudo-element rather than by making the
visual bigger. Keep a submenu's path to its parent forgiving — a diagonal "safe
triangle" beats a strict hover rectangle. Put destructive actions *far* from the
common ones.

---

## 6. Context as input

**Claim.** The interface already knows things: where the pointer came from, which
direction the user is scrolling, whether the last action was keyboard or mouse,
whether a value grew or shrank. Using that knowledge is free specificity.

**Examples.** A submenu opens left when there's no room on the right. A number
counter ticks up when the value increased and down when it decreased. A toast
enters from the edge nearest its trigger. Focus rings appear only for keyboard
navigation (`:focus-visible`). A list animates in the direction it was sorted.

**Test.** Do the same interaction from two different contexts. If the result is
pixel-identical, context is being ignored.

---

## 7. Fidgetability

**Claim.** Good interfaces are pleasant to poke at with no goal. That pleasantness
comes from immediate, proportional, reversible feedback — the element responds to
partial input, not only to completed input.

**Examples.** A toggle that follows the drag before it commits. A button that
depresses on `:active` and springs back. A slider whose thumb scales while held.

**Anti-pattern.** Fidgetability applied to destructive or high-frequency controls.
A delete button should not be fun to press.

---

## 8. Motion serves the state change

**Claim.** Every animation should be explainable in one sentence: *"it moves this way
because the state went from A to B."* If the sentence is *"because it looks cool"*,
the motion is decoration, and decoration has a budget of roughly zero on surfaces
users touch a hundred times a day.

**Corollary.** Animate what the user is *navigating*; do not animate what the user is
*reading*. Text that fades in on scroll is hostile to anyone scanning for
information. Reserve entrance choreography for marketing pages.

**Test.** Remove the animation. Is the interface harder to understand? If not, the
animation was decoration.

---

## 9. Draw every state

**Claim.** The default state is the smallest part of the work. The complete set is:
default, hover, focus-visible, active/pressed, selected, disabled, loading, empty,
partial, error, success, and offline/stale.

**Test.** Grep the component for `disabled`, `error`, `loading`, `empty`. If a state
has no branch, it has no design, and it will be built badly under deadline pressure
by whoever hits it first.

**Notes.** Disabled controls should say *why* they're disabled — a tooltip on a
wrapper, since disabled elements don't fire pointer events. Empty states are the
best onboarding surface you have. Error states should preserve the user's input.

---

## 10. Optical over mathematical

**Claim.** The eye is the acceptance test. Mathematically centered is often visually
wrong.

**Specifics that recur.**
- A play triangle centered by bounding box looks left-heavy; shift it right.
- Nested corner radii: `inner = outer − padding`. Equal radii on nested boxes look
  pinched.
- Optical size: large text needs tighter tracking and lighter weight; small text
  needs looser tracking.
- Circles and triangles need to overshoot a square's bounds to look the same size.
- Uppercase and all-caps labels need positive letter-spacing; body text does not.
- A 1px border at 2× DPR is not a hairline. Use `0.5px` or a scaled pseudo-element
  when you actually want a hairline.

---

## 11. Depth is light, not shadow

**Claim.** A single large blurred black shadow is the tell of untuned UI. Real depth
comes from layering: a tight, nearly opaque contact shadow plus a wide, very faint
ambient one, both tinted toward the background hue rather than pure black.

**Test.** Set the shadow color to pure `rgba(0,0,0,…)` and compare against a version
tinted with the surface hue. The tinted one will look attached to the page.

---

## 12. Consistency is a feature, novelty is a cost

**Claim.** Two easing curves and three durations, used everywhere, beat twelve
carefully chosen ones. Tokenize them. An interface reads as crafted when its motion
is recognizably *the same system* across surfaces.

**Fix.** Put durations and curves in CSS custom properties or a theme object at the
start of the project, and treat a new value as a change request, not a local decision.
