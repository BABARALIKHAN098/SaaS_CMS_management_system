# Student Portal design system

The portal uses neutral surfaces, one tenant accent, and clear labels for actions and statuses. Use the same control styling on every page so students can recognize an action wherever it appears.

## Tokens

The root layout loads [tokens.css](../frontend/app/tokens.css) before shared styles.

| Purpose | Tokens |
| --- | --- |
| Tenant accent | `--brand`, `--brand-hover`, `--on-brand`, `--brand-soft`, `--brand-border`, `--brand-text` |
| Page and controls | `--background`, `--surface`, `--surface-raised`, `--surface-muted`, `--text`, `--muted`, `--border`, `--control-border` |
| Status | `--success`, `--warning`, `--danger`, `--info` and their `-soft` backgrounds |
| Typography and layout | `--font-ui`, `--type-*`, `--leading-*`, `--weight-*`, `--space-*`, `--content-width` |
| Shape and stacking | `--radius-*`, `--border-width`, `--shadow-*`, `--layer-*` |
| Focus and motion | `--focus-ring`, `--focus-width`, `--motion-fast`, `--motion-ease` |

Change `--font-ui` to adjust the font stack. Keep fallbacks that can render Hindi and Urdu. The portal uses installed fonts under their platform or vendor terms. It distributes no font files.

## Tenant branding

To change a client's accent, ask the portal administrator to enter a six-digit hex color in the tenant's existing primary color field. The same color appears on sign-in and inside the portal. The portal automatically chooses white or black text for elements filled with that color. Preview the client in both appearances using **Dark mode** in the top bar. The tenant also has existing logo and sign-in background fields. The sign-in background is already used, and displaying the uploaded logo is pending.

## Shared components

- Use `PageShell` on signed-in pages. It provides the tenant identity, primary links, account action, and theme toggle. On narrow screens, **Menu** opens the same primary links in a dialog.
- Use `panel` for grouped content, `responsive-table` for desktop tables, and `mobile-card-list` for the corresponding narrow layouts. Preserve the same labels and values in both layouts.
- Use the shared page states for loading, empty results, errors, and expired sessions. Status labels should spell out the state and keep decorative icons hidden from assistive technology.
- Keep keyboard focus visible and use a native control for each interactive element. Use the shared motion duration and remove animations when reduced motion is requested.

Use fictional data in development screenshots. Use original or licensed assets and record their provenance in [DECISIONS.md](../DECISIONS.md).
