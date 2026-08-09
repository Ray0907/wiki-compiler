# good-taste

A portable agent skill for design-engineering taste: motion timing, easing curves,
spring physics, interaction states, feedback, and the invisible details that separate
shipped-looking UI from crafted UI.

Built as a reference over seven sources — [Interface Craft](https://www.interfacecraft.dev/),
[Devouring Details](https://devouringdetails.com/), [Invisible Details](https://invisibledetails.com/),
[Motion](https://motion.dev/), [easings.net](https://easings.net/),
[motion-primitives](https://motion-primitives.com/) and [React Bits](https://reactbits.dev/).
See [`references/sources.md`](references/sources.md) for what each is authoritative for.

## What's in it

| File | For |
| --- | --- |
| `SKILL.md` | Claude Code / Claude.ai entry point (YAML frontmatter + body) |
| `AGENTS.md` | Codex / Cursor / any `AGENTS.md`-reading agent — self-contained |
| `references/principles.md` | 12 named principles, each with a test you can run |
| `references/motion.md` | Duration bands, easing selection, springs, stagger, perf, reduced motion |
| `references/easings.md` | The full easings.net cubic-bezier table, as tokens |
| `references/libraries.md` | Motion / motion-primitives / React Bits — and when not to use them |
| `references/checklist.md` | Review pass, ordered by defect frequency |
| `references/sources.md` | Provenance and citation guidance |

Both entry points describe the same skill. `SKILL.md` relies on progressive disclosure
(short body, references loaded on demand); `AGENTS.md` inlines the hard rules so an
agent with no file-reading budget still gets the important half.

## Install

### Claude Code

```bash
# personal — available in every project
mkdir -p ~/.claude/skills && cp -r skills/good-taste ~/.claude/skills/

# or per project — commit it with the repo
mkdir -p .claude/skills && cp -r skills/good-taste .claude/skills/
```

The skill announces itself by `description`; Claude loads the body when a task matches.
Force it with `/good-taste` or "use the good-taste skill".

### Claude.ai / Claude Desktop

Zip the `good-taste/` directory and upload it under Settings → Capabilities → Skills.

### Codex

Codex reads `AGENTS.md` from the working directory upward. Add a pointer in your root
`AGENTS.md`:

```markdown
## UI work
For any front-end work involving animation, transitions, or interaction states,
follow `skills/good-taste/AGENTS.md` and its `references/`.
```

### Cursor / Windsurf / Zed / Copilot / Aider

Same pointer as Codex — these all read `AGENTS.md`. For Cursor you can additionally
add a rule at `.cursor/rules/good-taste.mdc` with
`globs: ["**/*.tsx", "**/*.jsx", "**/*.css"]` that references this directory.

### Anything else

Point the agent at `skills/good-taste/AGENTS.md`. It has no tool dependencies, no
scripts, and no runtime — it is plain Markdown.

## Design notes

- **Every rule has a number, a direction, or a test.** The skill is meant to be applied
  without a human in the loop, so "make it feel nicer" is never the guidance.
- **Rules are split into defects and craft.** Defects get fixed silently; craft items
  get raised with the fix attached. `references/checklist.md` keeps them separate.
- **The checklist is ordered by defect frequency**, not by topic, so a partial pass
  is still a useful pass.
- **Numeric guidance is labelled as consensus, not citation.** Transcribed values
  (the easing table, API surfaces, component lists) name their source; synthesized
  ranges say so in `references/sources.md`.

## License

MIT. The sources it references keep their own licenses — note in particular that
React Bits is MIT + Commons Clause.
