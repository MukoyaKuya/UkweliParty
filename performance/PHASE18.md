# Phase 18 accessibility audit

Expanded axe-core 4.14.1 browser scans on the home and registration pages at
390 and 1440 CSS pixels found color contrast issues, a heading order issue,
and a marquee outside a landmark. At the mobile width, the closed More
Navigation dialog also exposed focusable descendants while marked
`aria-hidden`.

The dialog now uses the `inert` attribute while closed, and the menu script
updates `inert` with its open state. The follow-up scan passed with zero axe
violations on the home and registration pages at both viewport widths. The
full scan now runs in the default browser check, so CI will gate all axe
rules for these journeys.

The audit used a local debug container with a synthetic Mombasa county row.
It does not check screen readers or prove WCAG conformance. Other pages and
themes still need a full accessibility review.
