# Easing lookup

Cubic-bezier values as published on [easings.net](https://easings.net). Copy these
rather than inventing curves — a shared vocabulary is worth more than a bespoke one.

## The table

| Family | In (accelerate) | Out (decelerate) | InOut |
| --- | --- | --- | --- |
| **Sine** | `0.12, 0, 0.39, 0` | `0.61, 1, 0.88, 1` | `0.37, 0, 0.63, 1` |
| **Quad** | `0.11, 0, 0.5, 0` | `0.5, 1, 0.89, 1` | `0.45, 0, 0.55, 1` |
| **Cubic** | `0.32, 0, 0.67, 0` | `0.33, 1, 0.68, 1` | `0.65, 0, 0.35, 1` |
| **Quart** | `0.5, 0, 0.75, 0` | `0.25, 1, 0.5, 1` | `0.76, 0, 0.24, 1` |
| **Quint** | `0.64, 0, 0.78, 0` | `0.22, 1, 0.36, 1` | `0.83, 0, 0.17, 1` |
| **Expo** | `0.7, 0, 0.84, 0` | `0.16, 1, 0.3, 1` | `0.87, 0, 0.13, 1` |
| **Circ** | `0.55, 0, 1, 0.45` | `0, 0.55, 0.45, 1` | `0.85, 0, 0.15, 1` |
| **Back** | `0.36, 0, 0.66, -0.56` | `0.34, 1.56, 0.64, 1` | `0.68, -0.6, 0.32, 1.6` |
| **Elastic** | not expressible | not expressible | not expressible |
| **Bounce** | not expressible | not expressible | not expressible |

Use as `cubic-bezier(0.16, 1, 0.3, 1)` in CSS, or as the array `[0.16, 1, 0.3, 1]`
in Motion, GSAP and most JS animation libraries.

**Elastic and Bounce cannot be expressed as a cubic-bezier** — they reverse direction
more than once, and a cubic-bezier is monotonic in time. Use a JS easing function, a
spring, or `linear()` with sampled stops.

## Reading the numbers

A cubic-bezier is two control-point handles: `x1, y1, x2, y2`. `x` is time (must stay
in 0–1), `y` is progress (may leave 0–1).

- `y1 = 0` → starts from a standstill (an "in" curve).
- `y2 = 1` → arrives at a standstill (an "out" curve).
- `y` outside 0–1 → overshoot. That is the entire Back family.
- The further the family is down the table (Sine → Expo), the more extreme the
  contrast between fast and slow parts of the curve.

## Picking a family

| You want | Reach for |
| --- | --- |
| Barely-there smoothing on a fast micro-interaction | Sine, Quad |
| The everyday default for UI | Cubic, Quart |
| A confident, snappy arrival with a long settle | Quint, Expo |
| Mechanical / hard-edged, good for progress and reveals | Circ |
| A single moment of delight | Back — sparingly, never on repeated controls |
| Physicality, drag, interruption | A spring instead (see `motion.md`) |

## As design tokens

```css
:root {
  /* entrances */
  --ease-out-quad:  cubic-bezier(0.5, 1, 0.89, 1);
  --ease-out-cubic: cubic-bezier(0.33, 1, 0.68, 1);
  --ease-out-quart: cubic-bezier(0.25, 1, 0.5, 1);
  --ease-out-quint: cubic-bezier(0.22, 1, 0.36, 1);
  --ease-out-expo:  cubic-bezier(0.16, 1, 0.3, 1);

  /* exits */
  --ease-in-quad:   cubic-bezier(0.11, 0, 0.5, 0);
  --ease-in-cubic:  cubic-bezier(0.32, 0, 0.67, 0);
  --ease-in-expo:   cubic-bezier(0.7, 0, 0.84, 0);

  /* A → B */
  --ease-in-out-cubic: cubic-bezier(0.65, 0, 0.35, 1);
  --ease-in-out-quart: cubic-bezier(0.76, 0, 0.24, 1);

  /* delight */
  --ease-out-back:  cubic-bezier(0.34, 1.56, 0.64, 1);
}
```

Ship two or three of these, not all twelve. See "Consistency is a feature" in
`principles.md`.

## Note on `linear()`

Modern CSS supports the `linear()` easing function, which approximates any curve —
including elastic and bounce — with a list of sampled stops:

```css
/* an approximate bounce-out */
transition-timing-function: linear(
  0, 0.063, 0.25, 0.563, 1 36.4%, 0.812, 0.75, 0.813, 1 72.7%, 0.953, 0.938, 0.953, 1
);
```

Motion can generate these from a spring config, which is the cleanest way to get
spring physics in pure CSS with no JS at runtime.
