---
name: "SocialPilot Publishing Engine"
description: "Modern, spacious multi-tenant SaaS design system for SocialPilot's Post Scheduling and Publishing Engine, featuring a #131D2F dark navy sidebar, #365CD8 primary accent, Inter typography, and full light/dark mode support."
---

## Overview

SocialPilot is a modern, professional multi-tenant SaaS platform for social media management. The Post Scheduling and Publishing Engine extends SocialPilot with high-precision scheduling, real-time multi-account publishing progress, failure recovery, and recurring post automation.

The visual direction is **Corporate / Modern Minimalist**: crisp surfaces, generous whitespace, clear typographic hierarchy, and restrained semantic status indicators. A persistent `#131D2F` dark navy collapsible sidebar anchors navigation across both light and dark modes, while `#365CD8` serves as the primary interactive accent.

## Colors

The palette anchors on SocialPilot's `#365CD8` primary blue and `#131D2F` dark navy sidebar, paired with cool slate neutrals and semantic status tokens for publishing states (`success`, `warning`, `error`, `info`).

- **Brand & Sidebar:** `sidebar-navy` (`#131D2F`) is used for the persistent collapsible navigation rail in both light and dark modes. `brand-blue` (`#365CD8`) is the primary brand accent.
- **Light Mode:** Clean `#F8F9FF` canvas with `#FFFFFF` elevated cards (`surface-container-lowest`) and `#0B1C30` high-contrast slate ink.
- **Dark Mode:** Deep `#0B1120` / `#031427` navy-slate canvas with `#102034` and `#1B2B3F` elevated containers and `#D3E4FE` crisp text—never pure `#000000`.
- **Semantic Statuses:** Strictly reserved for publishing states (`Published`, `Publishing`, `Queued`, `Retry Scheduled`, `Failed`, `Verification Required`, `Cancelled`). Always pair color with an icon and text label.

```yaml
colors:
  brand-blue: "#365CD8"
  on-brand-blue: "#FFFFFF"
  sidebar-navy: "#131D2F"
  on-sidebar-navy: "#E2E8F0"
  sidebar-navy-hover: "#1E293B"
  sidebar-navy-active: "#365CD8"
  sidebar-navy-border: "#253349"
  light:
    primary: "#365CD8"
    on-primary: "#FFFFFF"
    primary-container: "#DCE1FF"
    on-primary-container: "#001551"
    secondary: "#505C8C"
    on-secondary: "#FFFFFF"
    secondary-container: "#E5EEFF"
    on-secondary-container: "#212D5B"
    background: "#F8F9FF"
    on-background: "#0B1C30"
    surface: "#F8F9FF"
    surface-dim: "#E5EEFF"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F1F5FF"
    surface-container: "#E8EEFA"
    surface-container-high: "#DCE4F5"
    surface-container-highest: "#D3E4FE"
    on-surface: "#0B1C30"
    on-surface-variant: "#444654"
    outline: "#747685"
    outline-variant: "#CBD5E1"
    error: "#BF0715"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000B"
    success: "#006E2D"
    on-success: "#FFFFFF"
    success-container: "#DCFCE7"
    on-success-container: "#002109"
    warning: "#904D00"
    on-warning: "#FFFFFF"
    warning-container: "#FEF3C7"
    on-warning-container: "#2F1500"
    info: "#006398"
    on-info: "#FFFFFF"
    info-container: "#E0F2FE"
    on-info-container: "#001D31"
  dark:
    primary: "#B7C4FF"
    on-primary: "#002681"
    primary-container: "#365CD8"
    on-primary-container: "#FFFFFF"
    secondary: "#B8C4FB"
    on-secondary: "#212D5B"
    secondary-container: "#1E293B"
    on-secondary-container: "#CBD5E1"
    background: "#09111E"
    on-background: "#E2E8F0"
    surface: "#09111E"
    surface-dim: "#050B14"
    surface-bright: "#1E293B"
    surface-container-lowest: "#0F172A"
    surface-container-low: "#131D2F"
    surface-container: "#182438"
    surface-container-high: "#1E2C44"
    surface-container-highest: "#26364F"
    on-surface: "#E2E8F0"
    on-surface-variant: "#94A3B8"
    outline: "#64748B"
    outline-variant: "#26354D"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#7F1D1D"
    on-error-container: "#FEE2E2"
    success: "#62DF7D"
    on-success: "#003914"
    success-container: "#14532D"
    on-success-container: "#DCFCE7"
    warning: "#FFB77D"
    on-warning: "#4D2600"
    warning-container: "#78350F"
    on-warning-container: "#FEF3C7"
    info: "#93CCFF"
    on-info: "#003351"
    info-container: "#0C4A6E"
    on-info-container: "#E0F2FE"
```

## Typography

**Inter** is used across all display, headline, title, body, and label roles for clean, high-density SaaS legibility, with **JetBrains Mono** reserved for timestamps, retry counters, and technical identifiers. Use `tabular-nums` on all metrics, dates, and table columns.

For icons, use inline `<svg>` icons in the **Lucide** style (`24x24` viewBox, `1.75px` stroke width, `stroke-linecap="round"`, `stroke-linejoin="round"`) for all UI and social platform icons; do not load or use icon fonts.

```yaml
typography:
  headline-lg:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.5px
  headline-lg-mobile:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Inter"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.1px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  title-sm:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.2px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop layouts use a fixed `240px` collapsible `#131D2F` sidebar on the left and a fluid main content area (`max-w-[1440px]`) with `24px`–`32px` page padding. Tablet (`768px`) collapses the sidebar to a `72px` icon rail or slide-over drawer. Mobile (`390px`) uses a top app bar with drawer trigger and a bottom navigation bar for primary publishing actions.

All spacing follows a strict `4px` / `8px` grid. Keep component-internal padding (`8px`, `12px`, `16px`) distinct from page and section spacing (`24px`, `32px`).

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is conveyed through **tonal surface layering** paired with **1px low-contrast borders** (`outline-variant`), reserving subtle ambient shadows only for floating modals, dropdowns, and popovers. Never pair heavy drop shadows with thick borders.

## Shapes

Clean, modern SaaS geometry: `8px` default radius for buttons and inputs, `12px` for cards and panels, `16px` for modal dialogs, and `9999px` (`full`) for status pills and avatars.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp and functional. Interactive hover/focus transitions complete in `120ms`, while dialogs and drawers enter smoothly in `200ms` with deceleration. Honor `prefers-reduced-motion` and animate only `transform`, `opacity`, and color.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Clear, calm, operational, and trustworthy. Avoid hype or marketing fluff.
- **Capitalisation:** Sentence case for all page titles, table headers, form labels, and buttons (`Schedule Post`, `Retry Eligible Accounts`, `Confirm Cancellation`).
- **Action Labels:** Always use verb + noun (`Confirm Schedule`, `Confirm Publish`, `Reconnect Account`, `Keep Scheduled`).
- **Error & Empty States:** State what happened plainly, why it matters, and offer the exact next action (`Reconnect Account` for expired OAuth, `Retry Now` for transient network errors). Never expose raw tokens or internal credentials.
- **Numbers & Dates:** Format dates consistently (`Dec 22, 2026 · 09:30 AM EST`) with `tabular-nums`, and always display the organization timezone (`America/New_York (EST)`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
