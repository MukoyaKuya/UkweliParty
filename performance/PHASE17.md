# Phase 17 mobile layout stability

Lighthouse 13.8.0 ran against the local Phase 16 and Phase 17 Docker images
on 12 December 2026. The mobile audit used Chrome headless and Lighthouse's
mobile emulation. The first run scored 0.96, with LCP 2.5 seconds and CLS
0.053. It flagged two footer SVGs without intrinsic dimensions. Both images
used responsive CSS widths and automatic heights, so their rendered space
was not reserved before image load.

The footer SVG elements now declare their intrinsic dimensions. A repeat
mobile audit found CLS 0 and no unsized images. LCP remained 2.5 seconds,
and the score was 0.85, showing that Lighthouse's overall score varied
between runs. A trace retry was needed after Lighthouse reported NO_NAVSTART.

The browser registration flow passed at 390 and 1440 pixels. Seven axe rules
reported no violations on the home and join pages. The three homepage query
budget tests passed. Ruff passed for the request utility. This local change
does not establish field CLS, LCP or production performance.
