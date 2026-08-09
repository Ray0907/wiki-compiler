# Libraries

What to reach for, and — more importantly — when not to.

---

## The taste rule for component libraries

**Product chrome and marketing surfaces have opposite budgets.**

A button the user presses eighty times a day should be quiet, fast, and boring. A
hero section the user sees once should earn attention. Copying a scroll-velocity
text-distortion effect into a settings page is the most common way a codebase
acquires bad taste — not by animating too little, but by animating the wrong surface.

Before installing anything, answer: *how many times will one user see this?* Over
about ten, the animation budget collapses to press feedback and state transitions.

**Prefer copy-in over dependency.** Both libraries below are designed to be copied
into your repo. That is a feature: you own the file, you can delete two thirds of it,
and you can retune the timings to your tokens. Do exactly that — a pasted component
that still carries the library's default 800ms `ease` is a component you have not
actually adopted.

---

## Motion — `motion.dev`

The animation engine, formerly Framer Motion. Hybrid engine that drives the browser's
native animation APIs where it can and JS where it must, targeting GPU-accelerated
animation at high frame rates. Available for React, JavaScript (vanilla) and Vue.

**Core JS API**

| Export | Use |
| --- | --- |
| `animate()` | Imperative animation of elements, values or objects |
| `scroll()` | Scroll-linked and scroll-triggered animation |
| `inView()` | Fire when an element enters the viewport |
| `spring()` | Generate a spring — including as pure CSS `linear()` output |
| `stagger()` | Compose per-item delays into a transition |

**React API**

| Export | Use |
| --- | --- |
| `motion.*` | Prefix any HTML/SVG tag to unlock `animate`, `whileHover`, `whileTap`, `exit`, `drag` |
| `AnimatePresence` | Animate components as they unmount |
| `layout` / `layoutId` | Turn layout changes into transforms; shared-element continuity |
| `LayoutGroup` | Coordinate layout animations across siblings |
| `useMotionValue` | A value that updates outside React's render cycle |
| `useTransform` | Map one motion value onto another |
| `useSpring` | Smooth a motion value with spring physics |
| `useScroll` | Scroll progress as motion values |
| `useReducedMotion` | Branch on the OS accessibility setting |
| `MotionConfig` | Set `reducedMotion="user"` and shared transitions for a subtree |

**Taste notes**

- `layout` is the correct answer almost every time you were about to animate `height`
  or `width`. It measures before and after and animates the delta as a transform.
- `layoutId` gives you shared-element transitions for roughly free — a grid thumbnail
  that becomes a detail hero. This is the highest ratio of perceived craft to code in
  the whole library.
- Motion values (`useMotionValue` + `useTransform`) bypass React re-renders. Use them
  for anything driven by pointer position or scroll; `useState` on `mousemove` is a
  performance defect.
- `whileTap` costs one line and buys most of the "fidgetability" from
  `principles.md`. A `scale: 0.97` press state on every button is the cheapest taste
  upgrade available.
- Set `<MotionConfig reducedMotion="user">` once at the app root and stop worrying
  about rule 3 in `SKILL.md`.

---

## motion-primitives — `motion-primitives.com`

A UI kit of animated React components built on **Motion + Tailwind CSS**, in the
shadcn idiom: copy the source into your project, don't install a black box. Roughly
three dozen primitives.

**What's in it** — Animated Group, Animated Number, Sliding Number, Border Trail,
Carousel, Cursor, Dialog, Morphing Dialog, Morphing Popover, Disclosure, Dock,
Glow Effect, Image Comparison, In View, Infinite Slider, Magnetic, Progressive Blur,
Scroll Progress, Spinning Text, Spotlight, Text Effect, Text Loop, Text Morph,
Text Roll, Text Scramble, Text Shimmer, Text Shimmer Wave, Tilt, Toolbar Dynamic,
Toolbar Expandable, Transition Panel.

**Reach for it when**

- You need a **morphing dialog or popover** — the surface grows from its trigger.
  This is principle 3 (Origin) implemented correctly, and it is annoying to write.
- You need an **animated number** that counts and respects direction of change
  (principle 6, Context as input).
- You need **staggered entrance for a group** — `Animated Group` with `In View` is
  the well-trodden version of what you were about to hand-roll.
- You need a **dock**, **transition panel**, or **expandable toolbar** — shared-layout
  choreography that is easy to get subtly wrong.

**Be careful with** — Cursor, Spotlight, Border Trail, Glow Effect, Spinning Text,
Text Scramble. These are attention-grabbers. Marketing surfaces only.

---

## React Bits — `reactbits.dev`

A large open-source collection — 165+ and growing — of animated, interactive React
components. Four categories: **text animations**, **animations**, **components**, and
**backgrounds**. Every component ships in four variants: JS+CSS, JS+Tailwind,
TS+CSS, TS+Tailwind, so it drops into whatever the project already uses.

Install via the `shadcn` or `jsrepo` CLI, or copy the source from the component page.
Minimal dependencies, tree-shakeable. Licensed MIT + Commons Clause — free for
personal and commercial use, but read the Commons Clause before you build a product
whose value *is* the components.

**Reach for it when** you need a landing page, a launch announcement, a portfolio, a
docs hero — surfaces where the animation *is* part of the message. The animated
backgrounds and text effects are the strongest part of the catalogue and are
genuinely tedious to write from scratch.

**Do not reach for it** for dashboards, forms, tables, settings, or anything an
operator uses all day. Decorative backgrounds are also the easiest way to tank
performance on low-end hardware — several are canvas or WebGL, so measure before
shipping, and gate them behind `prefers-reduced-motion`.

---

## Choosing between them

| Need | Go to |
| --- | --- |
| The animation engine itself | Motion |
| Product UI that needs choreography (dialogs, panels, docks, lists) | motion-primitives |
| Marketing / landing visual effects, backgrounds, text treatments | React Bits |
| A curve, a duration, a spring config | `motion.md` and `easings.md` in this skill |

---

## Adoption checklist

When you copy a component in from any library:

- [ ] Retune durations and curves to the project's tokens — delete the library's defaults.
- [ ] Delete props and branches the project will never use.
- [ ] Confirm it only animates `transform` / `opacity` / `filter` / `clip-path`.
- [ ] Add or verify `prefers-reduced-motion` handling.
- [ ] Check the keyboard path: focus visible, Escape closes, focus returns to trigger.
- [ ] Check it interrupts cleanly (principle 1).
- [ ] Record where it came from, in a comment or in the PR body, with the license.
