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

To change a client's accent, ask the portal administrator to enter a six-digit hex color in the tenant's existing primary color field. The same color appears on sign-in and inside the portal. The portal automatically chooses white or black text for elements filled with that color. Preview the client in both appearances using **Dark mode** in the top bar. Set the tenant logo field to an HTTPS URL or a path hosted by the portal. The logo appears at sign-in and in the header. Set the sign-in background field to an approved image URL. The portal uses a built-in gradient when the field is empty.

## Shared components

- Use `PageShell` on signed-in pages. It provides the tenant identity, primary links, account action, and theme toggle. The desktop **Menu** button collapses the grouped navigation. On narrow screens it opens the same primary links in a dialog.
- Use `panel` for grouped content, `responsive-table` for desktop tables, and `mobile-card-list` for the corresponding narrow layouts. Preserve the same labels and values in both layouts.
- Use the shared page states for loading, empty results, errors, and expired sessions. Status labels should spell out the state and keep decorative icons hidden from assistive technology.
- Keep keyboard focus visible and use a native control for each interactive element. Use the shared motion duration and remove animations when reduced motion is requested.

Run `npm run dev` from `frontend` and visit `http://localhost:3000/design` to preview the shared controls and switch the gallery appearance. Production builds exclude the gallery route.

Use fictional data in development screenshots. Use original or licensed assets and record their provenance in [DECISIONS.md](../DECISIONS.md).


## Component usage

| Component | Usage |
| --- | --- |
| Tenant mark | Display the configured logo at a fixed size. Use the tenant initial when the logo is missing or fails to load. |
| Buttons | Use the primary style for the main form action, secondary for ordinary actions, ghost for low-emphasis controls, and danger for destructive actions. Use visible loading text and the spinner while an action runs. |
| Cards and panels | Use a section with a heading for grouped information. Reserve hover movement for linked controls. |
| Table and mobile cards | Preserve the same visible data and labels in both forms. Place wide tables inside the scrollable wrapper and align numeric attendance columns at their end edge. |
| Forms | Associate each control with its label. Place help and errors beside the relevant control and include text in every error. |
| Status badge | Pair the status label with its indicator. Reserve danger for warnings that require action or describe an expired or absent status. |
| Progress bar | Supply the current percentage and, if available, the tenant attendance minimum. Keep the minimum in adjacent text or its accessible value. |
| Navigation | Let the current page or section carry `aria-current`. Let the native dialog handle Tab containment and Escape. Use breadcrumbs on detail pages with existing destinations. |
| Feedback | Use the existing skeleton, empty, retry, expired, and not-found states. Announce confirmations and session status through a live region. |

## Responsive and print checks

Check the portal at 360, 768, 1024, 1440 and 1920 pixels. The desktop sidebar hides at 960 pixels and data tables switch to cards at 640 pixels. Print layouts restore tables, wrap the weekly timetable, and remove navigation and interactive controls.

## Student Portal release

The account theme applies after sign-in. Without a saved account choice, the portal uses the device override or operating system setting. The top-bar notices dialog shows its unread count as text and preserves native keyboard dialog behavior. Quick links go to fixed student pages.

The release browser matrix checks both tenants in light and dark mode across five viewport widths. It includes grades, results, fees, events, announcements, services, course resources, and the calendar. The production smoke test runs against a Next.js build.
