# Motion design — Clichê Control 4.8.0

## Direction

The interface is an operational tool, not a motion showcase. The default experience stays calm. Premium Motion is an explicit per-user preference; `prefers-reduced-motion` always wins, and the `off` setting disables the motion layer. No animation blocks data entry, search, table interaction, or API completion.

## Patterns implemented

- **Staged page entrance:** page label, title, supporting text and actions arrive in a hierarchy; operational surfaces settle with a short stagger. The dashboard command search has its own dock-in motion instead of inheriting a generic fade.
- **Spatial navigation rail:** one indicator physically travels to the active section, reinforcing orientation without flashing a fresh marker on every click.
- **Dialog lifecycle:** modal entrance and exit use separate timing curves; focus moves into the dialog, stays trapped while open, Escape closes it, and focus returns to the invoking control.
- **Action feedback:** toast notifications have an intentional departure state. Search focus and pointer light are local to the active surface. Pointer updates are coalesced with `requestAnimationFrame`.
- **Theme hand-off:** the Appearance page uses the native View Transitions API when available; otherwise it applies the theme immediately.

## Design and engineering constraints

- CSS and JavaScript remain vanilla; no UI framework, runtime animation package, remote font, or third-party script was introduced.
- Motion is opt-in and uses mostly `transform` and `opacity`; pointer work is gated to mouse-like pointers and does not run when reduced motion is requested.
- No business routes, domain rules, data models, database schema, or production records were changed in 4.8.0.
- The app keeps its six theme identities and the existing per-user preference storage contract.

## Research references

- [Linear Method — A calmer interface for a product in motion](https://linear.app/method): reduce visual noise, make task-critical content prominent, and let navigation recede.
- [Rauno Freiberg — Craft](https://rauno.me/craft): examples including Toolbar Morph, Blur Reveal, X-Ray Interaction, Spatial Tooltip and microinteractions. Used as inspiration for precision and continuity, not copied as components.
- [Apple Human Interface Guidelines — Motion](https://developer.apple.com/design/human-interface-guidelines/motion): motion should communicate, be purposeful, and respect reduced-motion preferences.
- [Chrome — Same-document View Transitions](https://developer.chrome.com/docs/web-platform/view-transitions/same-document): native API for continuity between UI states, used progressively for theme preview.
- [Chrome — View Transitions API](https://developer.chrome.com/docs/web-platform/view-transitions): progressive enhancement and shared-state transition concepts.

## Validation boundary

Static CSS parsing, JavaScript syntax checks, Python compilation and isolated backend/frontend tests were run for this package. This environment did not provide a complete interactive browser acceptance session; the exact feel, timing and responsive layout should still be visually checked on the PP Print workstation before general rollout.
