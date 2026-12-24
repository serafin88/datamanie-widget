# BUG-01 - Dynamic Windows DPI scaling

Status: validated workaround in TEST9 and CLEANUP. CLEANUP passed all 27 automated checks and the Windows DPI 100 -> 150 -> 100%, live data and context menu regression.

## Observed behavior
Increasing Windows display scaling could clip the right and bottom edges of the widget. Decreasing DPI rendered correctly. Dragging the widget with the mouse or changing its scale through the menu restored rendering. Clicking, hovering and opening or closing the context menu did not.

Native window diagnostics confirmed a mismatch between expected and actual client dimensions. The exact underlying Qt behavior remains unconfirmed.

## Investigation
Layout invalidation, repainting, programmatic movement, rebuilding at the same scale and direct native Windows resizing did not reliably restore rendering. Direct native resizing corrected dimensions but produced a visually broken transparent window.

## Workaround
Poll the effective DPI signature every 250 ms. On Windows, a change in device pixel ratio starts a 600 ms single-shot timer. Defer while dragging or while a popup or modal dialog is active. Temporarily set the widget scale to 90%, then restore the selected scale immediately, using the existing Qt scale rebuild path. Restore position and clamp to the available screen. Neither temporary scale nor position is persisted by this operation. Apply in both DPI directions.

## Validation (TEST9)
User testing confirmed dynamic DPI changes in both directions at widget scales 50%, 75%, 100%, 125% and 200%. The 50%, 125% and 200% tests included Windows scaling 100 -> 150 -> 100%. Restart at Windows DPI 150% and widget scale 125% passed. No manual intervention was required. The 150% and 175% widget scales were not individually confirmed for dynamic DPI in TEST9.

## Accepted behavior
Brief clipping may occur during the system-wide redraw before automatic correction. The widget position may shift during Windows display scaling changes; the exact cause of the observed shift was not verified. This is accepted behavior.

## Maintenance
Do not remove or simplify the workaround without dynamic Windows DPI regression testing. The temporary scale transition is intentional.
