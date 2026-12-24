---
name: "SocialPilot — Campaign Management Design System"
description: "Modern multi-tenant SaaS design system for SocialPilot's Campaign Management module, featuring a deep navy collapsible sidebar, crisp royal blue primary accent, Inter typography, and dual light/dark themes."
---

## Overview

SocialPilot is a calm, spacious, and authoritative multi-tenant SaaS platform for social media scheduling and campaign orchestration. The interface balances high-density operational clarity with generous breathing room, pairing a signature deep navy collapsible navigation rail (`#131D2F`) with clean neutral workspaces and a decisive royal blue accent (`#365CD8`). Every screen is designed for marketing teams, agency owners, and content creators who need immediate status legibility, unambiguous permission boundaries, and zero visual clutter.

## Colors

The palette preserves SocialPilot's established **Sidebar Navy** (`#131D2F`) and **Brand Primary** (`#365CD8`) across both light and dark themes, paired with contrast-verified neutral surface tiers and semantic status tokens for campaign lifecycle states (Draft, Planned, Active, Paused, Completed, Archived) and publishing outcomes.

- **Sidebar Navy (`#131D2F`):** Dedicated to the collapsible left navigation rail and organization switcher chrome.
- **Brand Primary (`#365CD8`):** Reserved for primary actions, active navigation indicators, selected states, and progress fills.
- **Semantic Status:** Green (`success`), Amber (`warning`), Red (`error`), and Sky (`info`) communicate publishing and lifecycle states only—always paired with a text label or icon.
- **Platform Accents:** Distinct brand-aligned colors for LinkedIn, Instagram, Facebook, X / Twitter, and Pinterest calendar/account badges.

```yaml
colors:
  sidebar-navy: "#131D2F"
  sidebar-navy-hover: "#1E2B42"
  sidebar-navy-active: "#253552"
  on-sidebar-navy: "#F8FAFC"
  on-sidebar-navy-muted: "#94A3B8"
  brand-primary: "#365CD8"
  on-brand-primary: "#FFFFFF"
  platform-linkedin: "#0A66C2"
  platform-instagram: "#C11B54"
  platform-facebook: "#1464CC"
  platform-x: "#0F172A"
  platform-pinterest: "#C8001E"
  light:
    primary: "#365CD8"
    on-primary: "#FFFFFF"
    primary-container: "#DCE1FF"
    on-primary-container: "#001551"
    secondary: "#505C8C"
    on-secondary: "#FFFFFF"
    secondary-container: "#EFEFFF"
    on-secondary-container: "#212D5B"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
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
    background: "#F8FAFC"
    on-background: "#0B1C30"
    surface: "#F8FAFC"
    surface-dim: "#E2E8F0"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F1F5F9"
    surface-container: "#E2E8F0"
    surface-container-high: "#CBD5E1"
    on-surface: "#0F172A"
    on-surface-variant: "#475569"
    outline: "#64748B"
    outline-variant: "#E2E8F0"
    inverse-surface: "#1E293B"
    inverse-on-surface: "#F8FAFC"
  dark:
    primary: "#6989FF"
    on-primary: "#001551"
    primary-container: "#253E99"
    on-primary-container: "#DCE1FF"
    secondary: "#B8C4FB"
    on-secondary: "#212D5B"
    secondary-container: "#1E293B"
    on-secondary-container: "#DCE1FF"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#7F1D1D"
    on-error-container: "#FFDAD6"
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
    background: "#0B1120"
    on-background: "#F1F5F9"
    surface: "#0B1120"
    surface-dim: "#070C17"
    surface-bright: "#1E293B"
    surface-container-lowest: "#0F172A"
    surface-container-low: "#151F32"
    surface-container: "#1E293B"
    surface-container-high: "#283548"
    on-surface: "#F1F5F9"
    on-surface-variant: "#94A3B8"
    outline: "#64748B"
    outline-variant: "#283548"
    inverse-surface: "#F1F5F9"
    inverse-on-surface: "#0F172A"
```

## Typography

SocialPilot uses **Inter** across all interface headlines, navigation, body copy, and data tables for crisp legibility at dense SaaS scales, paired with **Spline Sans Mono** for timestamps, IDs, and tabular metrics. All numeric counts, dates, and progress percentages use `tabular-nums`.

Icons: Lucide

```yaml
typography:
  display-md:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.3px
  headline-md:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.2px
  title-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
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
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop layouts use a persistent `256px` collapsible left sidebar (`#131D2F`) and a fluid main workspace (`max-w-[1440px]`) with `24px`–`32px` page padding and a `12`-column CSS grid (`16px`–`24px` gutters). On tablet (`768px`) and mobile (`390px`), the sidebar collapses behind a drawer trigger, multi-column grids stack to 1–2 columns, and modals become full-width bottom sheets. All spacing derives from a strict `4px` / `8px` grid.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  2xl: 32px
  3xl: 48px
```

## Elevation & Depth

SocialPilot relies on **subtle surface-tier contrast and crisp 1px hairline borders** (`outline-variant`) rather than heavy drop shadows. Modals, dropdowns, and bottom sheets use a restrained ambient shadow (`0 12px 32px -8px rgba(15, 23, 42, 0.16)`) to separate floating overlays from the workspace without visual heaviness.

## Shapes

Corners are clean, modern, and geometric: `6px` (`sm`) for badges and compact inputs, `8px` (`DEFAULT`) for buttons and form controls, `12px` (`md`) for campaign cards and metric tiles, `16px` (`lg`) for modal dialogs and drawers, and `9999px` (`full`) for avatars and status pills.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and immediate. Hover and focus transitions complete in `120ms`, while dialogs, drawers, and bottom sheets enter smoothly in `200ms` with an ease-out curve. Nothing loops decoratively.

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

Copy is **clear, direct, and operational**. Use sentence case for headings, form labels, and table headers; use action-oriented verb phrases on buttons (`Create Campaign`, `Save as Draft`, `Confirm Pause`, `Add Selected Posts`). Never fabricate advertising budgets, ad spend, or engagement metrics (likes, impressions, ROI). Dates use `MMM D, YYYY` (e.g., `Jan 12, 2027`) with explicit timezone context (e.g., `America/New_York (EST)`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
