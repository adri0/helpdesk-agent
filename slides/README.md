# Talk slides

The slides for the Google ADK talk, built with [Slidev](https://sli.dev). They were ported from the earlier Claude Slides deck, with the same 28 slides and speaker notes, plus one new slide that steps through `agent.py` from v1 to v3.

## Run

From the repository root:

```bash
npm install
npm run dev -w slides       # opens the deck at http://localhost:3030
```

Press `p` for presenter mode with speaker notes, and `o` for the slide overview. Each slide's notes are the HTML comment at its end in `slides.md`.

## Export

```bash
npm run build -w slides         # static site in slides/dist
npm run export -w slides        # PDF, one page per click step
npm run export:pptx -w slides   # PowerPoint (each slide as an image)
```

Export needs Chromium. Run `npx playwright install chromium` once, or pass `--executable-path` to an installed Chrome.

## How the code slides work

- `slides.md` holds every slide. The look is Slidev's default theme in dark mode, with plain titles, thin outlined boxes and a quick fade between slides. `style.css` holds the few layouts on top of it (card grids, flow diagrams, two-column code slides), and `setup/shiki.ts` sets the `ayu-dark` code theme.
- The agent slide imports `v1/helpdesk/agent.py` straight from the repo with `<<< @/../v1/helpdesk/agent.py`, so it always matches the code. The repository root is an npm workspace only so that Slidev allows imports from outside `slides/`.
- `{*|11-16|9}` after a code block steps through line highlights, one click each.
- Every other Python and JSON block is copied exactly from the v1 to v6 code, labelled with its source file under the block. A line holding only `...` marks skipped lines, and everything between those lines is verbatim, indentation included. The "from v1 to v6" slide uses a `magic-move` block whose steps name their file on the first line. Traces in `text` blocks are copied from the versions' READMEs. JSON that a running server returns, like the agent card, is in a `jsonc` block, which `check_code.py` skips, and is copied from the v6 README.
- After the code changes, run `python slides/check_code.py` from the repo root: it lists every piece of a slide's code that no longer appears in `v*/`, so you know which slides to update.
