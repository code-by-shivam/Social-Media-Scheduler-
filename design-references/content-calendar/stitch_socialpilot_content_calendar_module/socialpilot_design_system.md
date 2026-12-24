---
name: "SocialPilot Design System"
description: "Modern, spacious multi-tenant SaaS design system for SocialPilot featuring a dark navy collapsible sidebar, cobalt primary accent, Inter typography, Lucide icons, and full light/dark theme support."
---

## Overview

SocialPilot is a multi-tenant social media scheduling and collaboration platform built for marketing teams, agencies, and enterprise organizations. The interface balances high information density—such as multi-week content calendars, hourly publishing timelines, and multi-account status matrices—with generous whitespace, crisp typographic hierarchy, and restrained color usage.

The design system follows a **Corporate / Modern** aesthetic anchored by a persistent `#131D2F` dark navy navigation rail, a `#365CD8` cobalt primary accent for key actions, and subtle tonal surface layering that adapts seamlessly between light and dark modes. Platform brand colors are used exclusively as thin structural accents, icons, and badges—never as heavy, saturated backgrounds—ensuring WCAG AA legibility across all calendar states.

## Colors

The palette is anchored by SocialPilot's dark navy navigation shell (`#131D2F`) and cobalt primary accent (`#365CD8`), paired with contrast-compliant Material 3 neutral surface tiers for both light and dark modes.

- **Brand & Navigation:** `sidebar-navy` (`#131D2F`) anchors the collapsible left navigation rail across both light and dark themes. `brand-accent` (`#365CD8`) highlights active primary CTAs and selected states.
- **Platform Accents:** Recognizable social network colors (`#0A66C2` LinkedIn, `#E4405F` Instagram, `#1877F2` Facebook, `#64748B` X / Twitter, `#E60023` Pinterest) are applied to 3px left borders, platform badges, and icons.
- **Semantic Statuses:** Distinct, accessible status tones communicate publishing lifecycle states (`Draft`, `Pending Approval`, `Approved`, `Scheduled`, `Queued`, `Publishing`, `Published`, `Partially Published`, `Retry Scheduled`, `Failed`, `Rejected`, `Cancelled`, `Verification Required`) without relying on color alone.

```yaml
colors:
  sidebar-navy: "#131D2F"
  on-sidebar-navy: "#E2E8F0"
  sidebar-navy-hover: "#1E2C45"
  sidebar-navy-active: "#263859"
  brand-accent: "#365CD8"
  on-brand-accent: "#FFFFFF"
  platform-linkedin: "#0A66C2"
  platform-instagram: "#E4405F"
  platform-facebook: "#1877F2"
  platform-twitter: "#64748B"
  platform-pinterest: "#E60023"
  light:
    primary: "#1141BF"
    on-primary: "#FFFFFF"
    primary-container: "#365CD8"
    on-primary-container: "#FFFFFF"
    secondary: "#505C8C"
    on-secondary: "#FFFFFF"
    secondary-container: "#DCE1FF"
    on-secondary-container: "#1F2B59"
    tertiary: "#863600"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFDBCB"
    on-tertiary-container: "#552000"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    success: "#15803D"
    on-success: "#FFFFFF"
    success-container: "#DCFCE7"
    on-success-container: "#14532D"
    warning: "#B45309"
    on-warning: "#FFFFFF"
    warning-container: "#FEF3C7"
    on-warning-container: "#78350F"
    info: "#1D4ED8"
    on-info: "#FFFFFF"
    info-container: "#DBEAFE"
    on-info-container: "#1E3A8A"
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
    outline-variant: "#CBD5E1"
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
    on-secondary-container: "#DCE1FF"
    tertiary: "#FFB692"
    on-tertiary: "#552000"
    tertiary-container: "#793100"
    on-tertiary-container: "#FFDBCB"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    success: "#86EFAC"
    on-success: "#052E16"
    success-container: "#14532D"
    on-success-container: "#DCFCE7"
    warning: "#FCD34D"
    on-warning: "#451A03"
    warning-container: "#78350F"
    on-warning-container: "#FEF3C7"
    info: "#93C5FD"
    on-info: "#172554"
    info-container: "#1E3A8A"
    on-info-container: "#DBEAFE"
    background: "#0B1120"
    on-background: "#F1F5F9"
    surface: "#0F172A"
    surface-dim: "#0B1120"
    surface-bright: "#1E293B"
    surface-container-lowest: "#090E1A"
    surface-container-low: "#131C31"
    surface-container: "#1E293B"
    surface-container-high: "#293548"
    surface-container-highest: "#334155"
    on-surface: "#F1F5F9"
    surface-variant: "#334155"
    on-surface-variant: "#9FACBF"
    outline: "#64748B"
    outline-variant: "#334155"
    inverse-surface: "#F1F5F9"
    inverse-on-surface: "#0F172A"
    inverse-primary: "#2B53CF"
```

## Typography

SocialPilot uses **Inter** across all display, headline, title, body, and label roles for crisp legibility at small calendar-card sizes, paired with **JetBrains Mono** for tabular timestamps, timezones, and post IDs.

Icons: Lucide

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.15px
  title-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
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
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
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

The application uses a **Fluid Full-Width Shell** on desktop (`>= 1024px`) with a collapsible `240px` (expanded) / `72px` (collapsed) dark navy sidebar and a full-bleed calendar workspace that maximizes horizontal and vertical grid space. On tablet (`768px–1023px`) and mobile (`< 768px`), the sidebar moves into an off-canvas drawer and multi-column grids collapse cleanly into stacked agenda or single-column views.

A strict **4px / 8px spacing scale** governs all internal padding, grid gutters, and header controls.

```yaml
spacing:
  gutter-2xs: 2px
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 16px
  gutter-xl: 24px
  gutter-2xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

SocialPilot uses **Low-Contrast Outlines** and **Tonal Surface Layering** for primary calendar grids, cards, and panels so dense schedules remain crisp and glare-free. Floating surfaces—such as the Quick-Create Popover, Post Details Drawer, and Confirmation/Conflict Modals—use subtle `outline-variant` borders paired with soft ambient elevation shadows to separate them from the calendar grid beneath.

## Shapes

Corners are crisp, structured, and modern: `6px` (`DEFAULT`) for buttons, inputs, and compact calendar event chips; `8px` (`md`) for event cards and popovers; `12px` (`lg`) for drawers, modals, and summary containers; and `9999px` (`full`) for status pills and avatars.

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  xl: 16px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp and functional, reinforcing spatial relationships without slowing down power users. Hover and focus transitions settle in `120ms`, while drawers and modals enter with a smooth decelerating curve over `220ms`. Drag-and-drop ghost previews and drop-zone highlights respond immediately (`100ms`). All motion respects `prefers-reduced-motion`.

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

- **Tone of voice:** Clear, dependable, and action-oriented. Never hype or jargon; communicate scheduling precision and queue behavior transparently.
- **Capitalisation:** Sentence case for body copy, status descriptions, and warnings; Title Case for navigation items, view names, and primary button labels (`Create Post`, `Confirm Reschedule`, `Choose Another Time`).
- **Terminology:** Use `Post` (not "Update" or "Item"), `Social Account` (not "Channel" or "Profile"), `Organization Timezone`, `Recurring Series`, and `Publishing Queue`.
- **Action labels:** Specific verb phrases (`Create New Post`, `Reschedule Occurrence`, `Manage Recurring Series`, `Duplicate as Draft`, `Cancel Schedule`).
- **Dates & times:** Always pair scheduled times with the active organization timezone (e.g., `Dec 22, 2026 · 09:30 AM EST`) using `tabular-nums`.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Drawer** → `@components/drawer.html` — `drawer-left`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
