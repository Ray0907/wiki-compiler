# Review checklist

Ordered by how often each item is actually wrong in real code. Work top to bottom and
stop when you run out of budget — the ordering is the value.

Report findings as `file:line — rule — the fix`. Do not report taste opinions without
a rule behind them.

---

## A. Defects (fix without asking)

- [ ] **A1. Layout properties animated.** Grep for `transition` / `animate` touching
      `width`, `height`, `top`, `left`, `right`, `bottom`, `margin`, `padding`,
      `border-width`, `font-size`. → Use `transform`, `scale`, layout projection, or
      `grid-template-rows: 0fr → 1fr`.
- [ ] **A2. No `prefers-reduced-motion` handling.** Any file that animates must be
      covered by a global reduced-motion rule or a per-component branch.
- [ ] **A3. `outline: none` with no replacement.** → `:focus-visible` ring with ≥3:1
      contrast against both the component and its background.
- [ ] **A4. Motion is the only signal.** Shake-on-error, pulse-on-new, color-only
      status. → Add text and the correct ARIA state.
- [ ] **A5. Uninterruptible transitions.** Pointer-events disabled during animation,
      `isAnimating` guards that swallow input, exit animations that must finish before
      the next open. → Animate from current value; prefer springs.
- [ ] **A6. Hit area below the floor.** < 44×44px on touch, < 24×24px on pointer. →
      Expand with padding or a pseudo-element, not by scaling the visual.
- [ ] **A7. `linear` on a start-and-stop transition.** → ease-out to enter, ease-in
      to exit.
- [ ] **A8. `useState` driven by `mousemove` / `scroll`.** Re-renders the tree every
      frame. → Motion values, CSS custom properties, or `requestAnimationFrame` on a ref.
- [ ] **A9. Spring bounce on `opacity`.** Overshoot clamps and visibly hitches. →
      Bounce belongs on `transform` only.
- [ ] **A10. Permanent `will-change`.** → Add before, remove after, or drop it.

## B. Craft (raise, with the fix attached)

- [ ] **B1. Exit is the same duration as enter.** → 0.7–0.8×.
- [ ] **B2. No origin.** Popover/menu/modal fades in from nowhere. → `transform-origin`
      at the trigger edge, plus a small scale (0.95 → 1).
- [ ] **B3. Spinner flashes.** Shown for a sub-300ms request. → Delay the spinner by
      ~300ms, or show nothing.
- [ ] **B4. Stagger too slow or unbounded.** → 20–60ms per item, total capped ~400ms;
      don't stagger content the user came to read.
- [ ] **B5. Missing press state.** Buttons and rows with hover but no `:active` /
      `whileTap`. → `scale: 0.97` and/or a darkening, 80–120ms.
- [ ] **B6. `ease` (the CSS keyword) used as a default.** → A named token from
      `easings.md`.
- [ ] **B7. Overshoot on a high-frequency control.** `ease-out-back` or `bounce > 0.3`
      on something pressed repeatedly. → Drop to `bounce: 0–0.15`.
- [ ] **B8. Duration sprawl.** More than ~4 distinct durations or ~3 curves across the
      codebase. → Tokenize.
- [ ] **B9. Single flat shadow.** One big blurred black blur. → Layer a tight contact
      shadow with a wide faint ambient one; tint toward the background hue.
- [ ] **B10. Nested radii equal.** → `inner = outer − padding`.
- [ ] **B11. Content animating on scroll.** Body text and search results fading in. →
      Remove; reserve for marketing.
- [ ] **B12. Optical alignment ignored.** Play triangles, icon-in-circle centering,
      all-caps tracking. → Nudge by eye.

## C. Completeness (list what is missing)

For each interactive component, confirm a designed branch exists for:

- [ ] default
- [ ] hover
- [ ] focus-visible
- [ ] active / pressed
- [ ] selected / checked
- [ ] disabled — *and* an explanation of why, on a wrapper (disabled elements don't
      fire pointer events, so a tooltip on the element itself never appears)
- [ ] loading
- [ ] empty
- [ ] partial / truncated / overflowing (long strings, 3-digit counts, RTL)
- [ ] error — with the user's input preserved
- [ ] success
- [ ] offline / stale

## D. Keyboard and screen reader

- [ ] Tab order follows visual order; no keyboard trap.
- [ ] Escape closes the topmost layer only.
- [ ] Focus moves into a dialog on open and returns to the trigger on close.
- [ ] Everything clickable is reachable and activatable by keyboard.
- [ ] Live regions announce async state changes (`aria-live`, `aria-busy`).
- [ ] Decorative motion is `aria-hidden`.

## E. The manual pass

Things no grep will find. Run the build and do these:

- [ ] Click the same control three times as fast as you can.
- [ ] Open and immediately close every overlay.
- [ ] Drag something and release without moving.
- [ ] Tab through the whole screen, then Shift-Tab back.
- [ ] Set the OS to reduced motion and repeat the happy path.
- [ ] Throttle CPU 4× and repeat the happy path.
- [ ] Zoom the browser to 200%.
- [ ] Paste a 200-character string into every text field.
- [ ] Switch to dark mode and check every shadow, border and overlay.

---

## Output template

```
### Defects
- src/components/Sheet.tsx:42 — A1, animates `height` — use `layout` or grid-rows trick
- src/components/Sheet.tsx:60 — A5, `pointerEvents: 'none'` while opening — allow interrupt

### Craft
- src/components/Menu.tsx:18 — B2, no transform-origin — anchor to trigger edge + scale 0.95→1

### Missing states
- src/components/UserRow.tsx — no empty, no error, no long-name truncation
```
