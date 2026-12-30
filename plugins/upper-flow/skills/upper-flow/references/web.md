# Web products

Respect the existing design. Give the main decision and its consequence the best space together. Make the subject recognizable without the brand name.

## Build one working slice

Make one complete item, its artwork and its action work in the first draft. Draw a simple subject inline before linking a richer asset. Keep that fallback until its replacement actually renders. Use real labels and a populated state. Make the next action obvious at phone and desktop widths.

- **Repeated items.** Compose one item in the actual slot. Give each subject its identifying shape and strongest light. Inspect image bounds at both aspect ratios. Resolve clipping by fitting or recomposing the art. Keep dates, labels, and floating controls away from distinguishing features. Then vary the items, check the final row and preserve consistent emphasis.
- **A workspace.** Keep selectable items, the result and a concise status visible together when they inform each other. On phones keep the current result or summary in reach while editing. Let long lists flow in the page. Avoid scroll traps, fixed heights that conceal content and tabs that hide the consequence of an action. Check the last item on the actual device width.
- **Forms and comparisons.** Use related fields, units, edits and error messages in reading order. Keep alternatives comparable on a common scale. Check long values and the next entry. Make totals, prices or progress derive from the current state, including after corrections.
- **Interactive explanations.** Share one model for geometry, labels, movement and answers. Check units, limits and an intermediate result independently. Keep the subject legible while operating it. Respect reduced motion.

## Verify the rendered page

Batch a desktop and a small-phone capture with the critical changed state. Use the actual browser, keyboard and pointer. Check focus, readable sizes, contrast and touch targets. Compare the first viewport with the bottom of long content. Look at the pictures at their displayed size. While a notice is still visible, try the next action near the bottom. Keep controls clear of overlays. For cropped art, nested scrolling or overlays, run `python3 S/layout.py index.html --together '.item' '.result' '.action'` with your selectors and capture _layout.html. For an inner list add `--reveal '.list > :last-child'` using a unique selector present at load. Capture _layout.html and _layout-reveal.html together and compare centre hits and visibility. Delete both copies. For `LAYOUT covered text`, read the heading and description at that scroll position. Fit the whole subject, or recompose for the slot if a fit makes it tiny. Compare at the same size and keep intentional crops. For original vector art consult [pictures](pictures.md) only if needed.

Exercise the whole journey, repeat it, then change an earlier choice. Verify an empty or invalid case, undo or correction, and reload when state should survive. Fix real errors and the largest visible weakness together. Recheck affected states and the actual delivery. Use the compact finish in upper-flow. For a standalone local page use `done.py check index.html --local` to include relative scripts and stylesheets. Inspect actual pictures and runtime errors separately.
