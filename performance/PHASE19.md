# Phase 19 browser change safety

The mobile More Navigation dialog now moves focus into the dialog when opened.
Closing it with Escape or the close button restores focus to its trigger. Its
closed state remains both `aria-hidden` and `inert`.

The Chrome browser check now exercises open, Escape close, focus entry,
focus restoration and inert state at 390 CSS pixels. The full axe scan runs on
home and join at 390 and 1440 pixels. All four page and viewport checks passed
with zero axe violations, and the registration download journey passed.

The browser suite ran locally against a disposable Docker image with mounted
working templates and styles. It does not establish hosted CI or production
behavior.
