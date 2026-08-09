# Sources

What this skill is built from, and which source is authoritative for what. When a rule
in this skill conflicts with a primary source, the primary source wins — update the
skill.

---

## The seven

### [interfacecraft.dev](https://www.interfacecraft.dev/) — Interface Craft

> "A working library for those committed to designing with uncommon care."

A growing library of 40+ articles, walkthroughs, interactive videos, skill files,
references and custom tools, organized into thematic collections. Much of it is
implementation-agnostic (neither Figma-specific nor code-specific), with some material
covering technical implementation with AI assistance. Assumes working familiarity with
interface design fundamentals.

**Authoritative for:** the craft mindset, refinement walkthroughs, what "uncommon care"
looks like applied to a real screen end to end.

### [devouringdetails.com](https://devouringdetails.com/) — Devouring Details

Rauno Freiberg's interactive course on interaction design — an interactive reference
manual rather than a tutorial. Three units: **Principles**, **Prototypes**,
**Resources**; 23 chapters and 23 downloadable React components on a custom platform.
No quizzes or step-by-step exercises — you interact with prototypes and are exposed to
the details the author pays attention to.

> "To devour details means to be fanatically obsessed with imbuing every aspect of
> your work with care."

**Authoritative for:** interruptibility, momentum, origin, fidgetability, context as
input, and code-first prototyping as a design method. Most of `principles.md` traces
here, via Rauno's earlier public essay *Invisible Details of Interaction Design*
(rauno.me/craft/interaction-design, also republished on Every), which frames great
interfaces as borrowing from physics (interruptibility, momentum), psychology
(Fitts's law, context as input) and sensory design (fidgetability, responsive feedback).

### [invisibledetails.com](https://invisibledetails.com/) — Invisible Details

> "The Art of Predictable Interfaces"

A course on "the timing, weight and small decisions that separate good software from
great." Two parts: **Notes**, which explain the principles, and **Practice**, which
breaks down real UI components step by step — the decisions, trade-offs and invisible
details behind each. Each lesson takes one topic (states, feedback, inputs, speed) and
shows how the author reasons about it. One-time purchase, kept forever.

**Authoritative for:** predictability as a design goal, state completeness, feedback
timing. The `principles.md` sections on drawing every state and responding inside
100ms, and section C of `checklist.md`, follow this framing.

### [motion.dev](https://motion.dev/) — Motion

The animation library, formerly Framer Motion, by Matt Perry / Motion Division. A
hybrid engine that combines JavaScript with native browser APIs for GPU-accelerated
animation, with bindings for React, JavaScript and Vue. Springs are configurable
physics-first (`stiffness`, `damping`, `mass`) or duration-first (`visualDuration`,
`bounce`); the latter can be generated as pure CSS.

**Authoritative for:** everything in `motion.md` about springs, layout projection,
motion values, and the React API surface. Check the docs before trusting this skill's
summary — the API moves.

### [easings.net](https://easings.net/) — Easing Functions Cheat Sheet

The canonical visual reference for the standard easing families, by Andrey Sitnik and
Ivan Solovev. Each function with its curve, its cubic-bezier control points, and
implementations across languages.

**Authoritative for:** every number in `easings.md`. The `linear`/Sine/Quad/Cubic/
Quart/Quint/Expo/Circ/Back cubic-bezier values are transcribed from it. Elastic and
Bounce are listed there too, but have no cubic-bezier form.

### [motion-primitives.com](https://motion-primitives.com/) — Motion-Primitives

> "UI kit to make beautiful, animated interfaces, faster."

Roughly three dozen animated React components built on Motion and Tailwind CSS, by
ibelick, distributed shadcn-style (copy the source in). Component list in
`libraries.md`.

**Authoritative for:** production-quality implementations of morphing dialogs and
popovers, docks, transition panels, animated numbers, and grouped/staggered entrances.

### [reactbits.dev](https://reactbits.dev/) — React Bits

> "An open source collection of animated, interactive & fully customizable React
> components for building memorable websites."

165+ components by David Haz, in four categories — text animations, animations,
components, backgrounds — each shipped in four variants (JS+CSS, JS+Tailwind, TS+CSS,
TS+Tailwind). Installed via the `shadcn` or `jsrepo` CLI, or copied manually.
Lightweight, tree-shakeable, minimal dependencies. **Licensed MIT + Commons Clause** —
free for personal and commercial use, with the Commons Clause restriction on selling
the components themselves.

**Authoritative for:** marketing-surface effects — animated backgrounds, text
treatments, decorative interactions.

---

## How to cite in agent output

When applying a rule, name the principle rather than the URL:

> `Menu.tsx:18` — no transform-origin (principle 3, Origin). Anchor to the trigger
> edge and add `scale: 0.95 → 1`.

When a decision is genuinely contested, link the source so a human can check it.

---

## Provenance and honesty

Two of the seven — Devouring Details and Invisible Details — are paid courses. Their
content is **not** reproduced here. What this skill carries is the publicly stated
framing plus the widely circulated principles from Rauno Freiberg's free essay, the
freely documented APIs (Motion, motion-primitives, React Bits) and the freely published
data (easings.net). If you own the courses, the highest-value edit to this skill is
replacing the summaries above with your own notes.

The numeric guidance in `motion.md` (duration bands, exit ratios, stagger windows,
bounce feel) is the working consensus of this community rather than a quotation from
any single source. Treat those numbers as strong defaults, not as citations. Where a
number is transcribed rather than synthesized — the cubic-bezier table in
`easings.md`, the Motion API surface, the component lists — the source is named above
and should be re-checked when it changes.
