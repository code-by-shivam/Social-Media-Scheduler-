---
name: "SocialPilot Analytics Design System"
description: "Modern multi-tenant SaaS analytics and reporting design system for SocialPilot with dark navy navigation, #365CD8 primary accent, Inter typography, and light/dark theme support."
---

## Overview

SocialPilot Analytics is a modern, professional SaaS interface designed for multi-tenant social media teams, agencies, and brand managers. It prioritizes clarity, data honesty, and scannable hierarchy across high-density analytics dashboards, comparison views, and operational reporting.

- **Design Style:** Corporate / Modern SaaS with crisp low-contrast borders, tonal surface elevation, and clean data visualizations.
- **Navigation Shell:** Persistent collapsible dark navy sidebar (`#131D2F`) paired with an organization switcher, permission-aware navigation, and a top utility bar.
- **Theme Polarity:** Supports both Light Mode (default) and Dark Mode with deliberate neutral tones and accessible contrast.

## Colors

The palette anchors on SocialPilot's dark navy navigation (`#131D2F`) and vibrant cobalt primary accent (`#365CD8`), supported by contrast-compliant Material-derived surface and text roles for both light and dark modes, plus semantic status and platform channel tokens.

- **Sidebar Navy (`#131D2F`):** Persistent navigation rail background across both light and dark modes.
- **Primary Accent (`#365CD8`):** Key actions, active navigation states, primary chart series, and focus rings.
- **Semantic Status:** Used exclusively for data states (growth, warnings, sync failures, rate limits)—never decoratively.
- **Platform Tokens:** Dedicated channel colors for LinkedIn, Instagram, Facebook, X / Twitter, and Pinterest.

```yaml
colors:
  sidebar-navy: "#131D2F"
  on-sidebar-navy: "#F1F5F9"
  sidebar-navy-muted: "#94A3B8"
  sidebar-navy-hover: "#1E293B"
  sidebar-navy-border: "#233047"
  primary-accent: "#365CD8"
  on-primary-accent: "#FFFFFF"
  success: "#15803D"
  on-success: "#FFFFFF"
  success-container: "#DCFCE7"
  on-success-container: "#14532D"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#78350F"
  info: "#0369A1"
  on-info: "#FFFFFF"
  info-container: "#E0F2FE"
  on-info-container: "#0C4A6E"
  linkedin: "#0A66C2"
  instagram: "#E1306C"
  facebook: "#1877F2"
  twitter-x: "#0F172A"
  pinterest: "#E60023"
  light:
    primary: "#1141BF"
    on-primary: "#FFFFFF"
    primary-container: "#365CD8"
    on-primary-container: "#FFFFFF"
    secondary: "#505C8C"
    on-secondary: "#FFFFFF"
    secondary-container: "#DCE1FF"
    on-secondary-container: "#212D5B"
    tertiary: "#863600"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFDBCB"
    on-tertiary-container: "#552000"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F8FAFC"
    on-background: "#0F172A"
    surface: "#FFFFFF"
    surface-dim: "#E2E8F0"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F8FAFC"
    surface-container: "#F1F5F9"
    surface-container-high: "#E2E8F0"
    surface-container-highest: "#CBD5E1"
    on-surface: "#0F172A"
    surface-variant: "#E2E8F0"
    on-surface-variant: "#475569"
    outline: "#64748B"
    outline-variant: "#E2E8F0"
    inverse-surface: "#1E293B"
    inverse-on-surface: "#F8FAFC"
    inverse-primary: "#B7C4FF"
  dark:
    primary: "#B7C4FF"
    on-primary: "#002681"
    primary-container: "#365CD8"
    on-primary-container: "#FFFFFF"
    secondary: "#B8C4FB"
    on-secondary: "#212D5B"
    secondary-container: "#384473"
    on-secondary-container: "#E0E4FF"
    tertiary: "#FFB692"
    on-tertiary: "#552000"
    tertiary-container: "#793100"
    on-tertiary-container: "#FFDBCB"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0B111E"
    on-background: "#F1F5F9"
    surface: "#111827"
    surface-dim: "#0B111E"
    surface-bright: "#1F2937"
    surface-container-lowest: "#090E1A"
    surface-container-low: "#151E30"
    surface-container: "#1B2538"
    surface-container-high: "#232E44"
    surface-container-highest: "#2D3A54"
    on-surface: "#F1F5F9"
    surface-variant: "#334155"
    on-surface-variant: "#9FACBF"
    outline: "#64748B"
    outline-variant: "#26334D"
    inverse-surface: "#F1F5F9"
    inverse-on-surface: "#0F172A"
    inverse-primary: "#2B53CF"
```

## Typography

SocialPilot uses **Inter** across all interface levels—from KPI figures and chart labels to dense data tables and report previews—paired with **JetBrains Mono** for timestamps, sync IDs, and technical codes. Numeric figures use `tabular-nums` for vertical alignment.

- **Icons:** Inline Lucide-style SVGs (`24x24` viewBox, `stroke="currentColor"`, `stroke-width="2"`, `stroke-linecap="round"`, `stroke-linejoin="round"`). Do not load or use Material Symbols.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.4px
  headline-md:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.15px
  title-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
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
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop screens use a persistent `240px` collapsible dark navy sidebar (`#131D2F`) and a fluid main workspace (`12-column` CSS Grid) with `24px` page margins and `16px`/`24px` grid gutters. Tablet and mobile viewports collapse the sidebar behind a drawer toggle, stack multi-column KPI and chart grids to 1–2 columns, and use bottom sheets for filters.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

Visual hierarchy relies on crisp `1px` `outline-variant` borders and tonal surface steps (`surface-container-low` behind `surface` cards) rather than heavy drop shadows. Floating overlays—such as the Post Analytics Drawer, Generate Report Modal, and Filter Popovers—use subtle ambient shadows (`0 12px 32px -8px rgba(15, 23, 42, 0.16)`) with no backdrop blur.

## Shapes

Clean, restrained corner radii signal precision and enterprise reliability. Cards and data panels use `12px` (`md`), inputs and buttons use `8px` (`DEFAULT`), compact badges and tags use `4px` (`sm`) or `full` (`9999px`) for status pills.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and immediate. Hover and focus transitions settle within `120ms`, while drawers and modals decelerate smoothly over `220ms`. Nothing animates purely for decoration, and `prefers-reduced-motion` is respected.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Clear, analytical, and transparent. Never exaggerate or use marketing buzzwords.
- **Data Honesty:** Display `N/A` for unsupported platform metrics rather than `0`. Distinguish unavailable historical periods from zero values. Never imply cross-platform reach totals represent deduplicated unique people.
- **Operational vs. Engagement:** Keep publishing reliability metrics (attempts, retries, failure reasons) clearly separated from audience engagement metrics.
- **Capitalization:** Sentence case for headings, buttons, and table headers; Title Case for navigation items and report names.
- **Numbers & Timestamps:** Use `tabular-nums` for all metrics, percentages, and dates. Always display organization timezone (e.g., `America/New_York (EST)`) alongside date ranges and sync timestamps.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
