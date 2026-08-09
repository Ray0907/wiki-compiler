# Motion

Timing, easing selection, springs, staggering, and performance. Numbers here are
defaults — deviate with a reason you can state.

---

## Choosing duration

Perception, roughly:

| Range | How it reads |
| --- | --- |
| < 100ms | Instant. Cause and effect feel fused. |
| 100–200ms | Fast, still clearly a transition. |
| 200–350ms | The comfortable middle for UI. |
| 350–500ms | Deliberate. Justify it with distance or size. |
| > 500ms | Sluggish on a control; acceptable for a page-level or narrative moment. |

Defaults by what is moving:

| Case | Enter | Exit |
| --- | --- | --- |
| Color, opacity, hover, press | 80–150ms | same |
| Tooltip, dropdown, popover, chip | 150–250ms | 120–180ms |
| Modal, dialog, sheet, drawer | 250–400ms | 200–300ms |
| Full-page / route transition | 300–500ms | 250–400ms |
| Toast entering the corner | 200–300ms | 150–250ms |

Three modifiers:

- **Exits are faster than entrances**, roughly 0.7–0.8×. The user has already decided;
  waiting for the old thing to leave is friction.
- **Distance scales duration sublinearly.** Doubling travel does not double the time.
  A rough rule: `duration ≈ base × (distance / baseDistance) ^ 0.5`, clamped.
- **More moving parts means shorter individual durations.** A staggered list of ten
  items should use ~150ms per item, not 300ms, or the total reads as a loading screen.

---

## Choosing easing

The direction is the decision; the exact curve is taste.

| Situation | Curve family | Why |
| --- | --- | --- |
| Entering, appearing, expanding | **ease-out** | Arrives fast, settles gently. Feels responsive. |
| Exiting, disappearing, collapsing | **ease-in** | Accelerates away. Gets out of the way. |
| Moving between two on-screen positions | **ease-in-out** | Both ends are visible; both need to be smooth. |
| Continuous or looping | **linear** | Spinners, marquees, progress fills only. |
| Gesture-driven or interruptible | **spring** | See below. |

Practical picks (values from `easings.md`):

```css
--ease-out-expo:  cubic-bezier(0.16, 1, 0.3, 1);    /* workhorse entrance */
--ease-out-quint: cubic-bezier(0.22, 1, 0.36, 1);   /* slightly softer entrance */
--ease-in-expo:   cubic-bezier(0.7, 0, 0.84, 0);    /* workhorse exit */
--ease-in-out:    cubic-bezier(0.65, 0, 0.35, 1);   /* easeInOutCubic, A→B moves */
--ease-out-back:  cubic-bezier(0.34, 1.56, 0.64, 1);/* overshoot; use sparingly */
```

Avoid the CSS keyword `ease` (equivalent to `cubic-bezier(0.25, 0.1, 0.25, 1)`). It
eases in *and* out on entrances, which is why default-styled UI feels mushy.

`ease-out-back` overshoots because its control points leave the 0–1 range. It is
delightful once per screen and exhausting twice. Never apply it to something the user
triggers repeatedly.

---

## Springs

**Use a spring when** the motion is driven by a gesture, can be interrupted, needs to
absorb velocity, or should feel physical (drag, sheet, toggle, reorder, layout shift).

**Use a duration + curve when** the change is discrete and deterministic (fade, color,
blur, a tooltip appearing).

### Motion's two spring modes

Motion (`motion.dev`) exposes springs two ways:

**Duration-based** — easier to reason about, and can be generated as pure CSS:

```js
transition: { type: "spring", visualDuration: 0.3, bounce: 0.2 }
```

- `visualDuration` — seconds until the animation *visually appears* to reach its
  target. Most of the movement happens before this time; the residual bounce happens
  after.
- `bounce` — 0 means no overshoot (critically damped); higher means more.

**Physics-based** — incorporates the velocity of an in-flight gesture or animation:

```js
transition: { type: "spring", stiffness: 400, damping: 30, mass: 1 }
```

- `stiffness` — how hard it pulls toward the target. Higher is snappier.
- `damping` — resistance. Lower overshoots more; too low oscillates forever.
- `mass` — inertia. Heavier feels slower and more substantial.

### Bounce values, by feel

| `bounce` | Reads as |
| --- | --- |
| 0 | Precise, mechanical. Good for anything data-dense. |
| 0.1–0.2 | The safe default for product UI. A hint of life. |
| 0.25–0.35 | Playful. Good for toggles, likes, confirmations. |
| > 0.4 | Toy-like. Marketing surfaces only. |

### Starting presets

```js
const spring = {
  snappy:  { type: "spring", visualDuration: 0.2, bounce: 0    },  // menus, tooltips
  default: { type: "spring", visualDuration: 0.3, bounce: 0.15 },  // most things
  gentle:  { type: "spring", visualDuration: 0.45, bounce: 0.1 },  // large surfaces
  bouncy:  { type: "spring", visualDuration: 0.35, bounce: 0.3 },  // toggles, badges
};
```

**Never put a bouncy spring on `opacity`.** Overshoot past 1 clamps, past 0 clamps —
you get a visible hitch. Bounce belongs on `transform` only.

---

## Staggering

Sequential entrance reads as intentional; simultaneous entrance reads as a page load.

- **Delay per item: 20–60ms.** Below 20ms it's imperceptible; above ~80ms the last
  item feels forgotten.
- **Cap the total.** `min(itemCount × delay, 400ms)`. For long lists, stagger the
  first 6–8 items and let the rest arrive together, or don't stagger at all.
- **Stagger from the origin.** A grid opening from a corner should stagger outward
  from that corner, not left-to-right.
- **Never stagger content the user came to read.** Search results, table rows and
  article text should be there when they're there.

In Motion, `stagger()` composes into a transition; in variant-based code
`staggerChildren` on the parent variant is the common idiom.

---

## Performance

**Animate only these four properties:**

| Property | Why it's safe |
| --- | --- |
| `transform` | Compositor-only. Translate, scale, rotate, skew. |
| `opacity` | Compositor-only. |
| `filter` | GPU, but expensive at large blur radii — measure. |
| `clip-path` | Usually compositor; test on low-end hardware. |

**Never animate** `width`, `height`, `top`, `left`, `right`, `bottom`, `margin`,
`padding`, `border-width`, `font-size`. Each triggers layout on every frame, and
layout is synchronous with everything else on the page.

For size changes that must animate: use `scale` with a counter-scaled child, or a
layout-projection tool (Motion's `layout` prop, which converts layout changes into
transforms automatically). For height-auto reveals, `grid-template-rows: 0fr → 1fr`
is a genuinely animatable modern alternative.

Other rules:

- `will-change` is a promise, not a hint. Set it just before the animation and remove
  it after. A permanent `will-change: transform` on many elements exhausts GPU memory.
- Prefer transforms over `background-position`, `box-shadow` and `border-radius`
  animations; those repaint.
- Animating `box-shadow` is expensive — animate the `opacity` of a pseudo-element
  that carries the shadow instead.
- Test on a mid-range Android device or with CPU throttled 4×. Desktop Chrome will
  hide every mistake in this list.

---

## Reduced motion

Ship this in the same commit as the motion, not in a follow-up.

```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

The blanket reset above is a floor, not a ceiling. Better is per-component intent:

- **Remove:** parallax, translation, scale, rotation, auto-playing loops, anything
  that moves large areas.
- **Keep:** opacity crossfades, color changes, and — always — the feedback itself.
  Reduced motion is not reduced information.

In Motion for React: `useReducedMotion()` for per-component branching, or
`<MotionConfig reducedMotion="user">` at the root to make the whole tree respect the
OS setting.
