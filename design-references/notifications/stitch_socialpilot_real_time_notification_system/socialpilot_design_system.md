---
name: "SocialPilot Notification & Real-Time Updates"
description: "Design system for SocialPilot's multi-tenant SaaS notification, real-time WebSocket status, and preference management module."
---

## Overview

SocialPilot is a multi-tenant social media scheduling and team collaboration platform built for agencies, marketing teams, and enterprise brands. The Notification and Real-Time Updates module extends the existing SocialPilot workspace with a calm, high-signal alert architecture that surfaces publishing outcomes, approval workflows, account health, campaign milestones, team changes, analytics syncs, and security events without interrupting daily content operations.

The visual language is **Corporate / Modern SaaS**: crisp neutral surfaces, a persistent dark navy collapsible sidebar (`#131D2F`), a confident cobalt primary accent (`#365CD8`), clean `Inter` typography, and restrained elevation that relies on subtle hairline borders and tonal surface steps rather than heavy drop shadows. Both Light and Dark themes are first-class citizens, sharing semantic status tokens paired with distinct semantic icons so state is never communicated by color alone.

## Colors

The palette preserves SocialPilot's established brand anchors—the dark navy sidebar (`#131D2F`) and cobalt primary accent (`#365CD8`)—paired with contrast-compliant light and dark surface hierarchies and semantic feedback roles.

- **Brand & Shell:** `#131D2F` anchors the collapsible left navigation rail across both light and dark modes; `#365CD8` drives primary actions, active focus rings, and unread indicators.
- **Light Mode Surfaces:** Cool-tinted off-white canvas (`#F9F9FF`) with pure white (`#FFFFFF`) elevated cards and dropdowns for crisp separation.
- **Dark Mode Surfaces:** Deep navy-slate canvas (`#091325`) with stepped slate containers (`#121C2E` to `#202A3D`) to avoid pure black halation.
- **Semantic Status:** Distinct green (success), amber (warning), crimson (error), and sky-blue (info) containers, always paired with high-contrast foreground text and semantic icons.

```yaml
colors:
  brand-primary: "#365CD8"
  on-brand-primary: "#FFFFFF"
  sidebar-navy: "#131D2F"
  on-sidebar-navy: "#F1F3FF"
  sidebar-navy-surface: "#1E2A40"
  on-sidebar-navy-surface: "#D9E2FB"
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
    error: "#BF0715"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000B"
    background: "#F9F9FF"
    on-background: "#121C2E"
    surface: "#F9F9FF"
    surface-dim: "#D0DAF3"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F1F3FF"
    surface-container: "#E8EEFF"
    surface-container-high: "#DFE8FF"
    surface-container-highest: "#D9E2FB"
    on-surface: "#121C2E"
    surface-variant: "#E0E1F3"
    on-surface-variant: "#444654"
    outline: "#747685"
    outline-variant: "#C4C5D6"
    inverse-surface: "#273043"
    inverse-on-surface: "#ECF0FF"
    inverse-primary: "#B7C4FF"
    success: "#006D30"
    on-success: "#FFFFFF"
    success-container: "#DCFCE7"
    on-success-container: "#00210A"
    warning: "#9B4500"
    on-warning: "#FFFFFF"
    warning-container: "#FFEDD5"
    on-warning-container: "#331200"
    info: "#006399"
    on-info: "#FFFFFF"
    info-container: "#E0F2FE"
    on-info-container: "#001D32"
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
    error-container: "#93000B"
    on-error-container: "#FFDAD6"
    background: "#091325"
    on-background: "#D9E2FB"
    surface: "#091325"
    surface-dim: "#040E1F"
    surface-bright: "#30394D"
    surface-container-lowest: "#040E1F"
    surface-container-low: "#121C2E"
    surface-container: "#162032"
    surface-container-high: "#202A3D"
    surface-container-highest: "#2B3548"
    on-surface: "#D9E2FB"
    surface-variant: "#2B3548"
    on-surface-variant: "#C4C5D6"
    outline: "#8E90A0"
    outline-variant: "#3D475B"
    inverse-surface: "#D9E2FB"
    inverse-on-surface: "#121C2E"
    inverse-primary: "#2B53CF"
    success: "#79DB8D"
    on-success: "#003916"
    success-container: "#005323"
    on-success-container: "#C5FFCA"
    warning: "#FFB68E"
    on-warning: "#532200"
    warning-container: "#763300"
    on-warning-container: "#FFDBCA"
    info: "#94CCFF"
    on-info: "#003352"
    info-container: "#004B74"
    on-info-container: "#CDE5FF"
```

## Typography

**Inter** is used across all UI roles—headlines, body copy, navigation, badges, and tabular timestamps—for maximum legibility in dense SaaS workflows. **JetBrains Mono** is reserved for technical identifiers, webhook/retry codes, and shortcut hints. All numeric counts, timestamps, and retention counters use `tabular-nums` so badges and lists remain aligned as values update in real time.

```yaml
typography:
  headline-lg:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: "Inter"
    fontSize: 22px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.01em
  title-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
  title-sm:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
  label-lg:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.02em
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
```

## Layout & Spacing

SocialPilot uses a **Fluid App-Shell Grid**: a fixed-width collapsible left navigation sidebar (`240px` expanded, `72px` collapsed) paired with a `64px` sticky global top header containing the organization switcher, global search, real-time connection indicator, and notification bell. Main content areas use a `1280px` max-width container with `24px` page padding on desktop (`16px` on mobile) and an `8px` base spacing grid (`4px` half-step for tight icon-label pairs).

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

Hierarchy relies on **Tonal Layers & Crisp Hairline Borders** rather than heavy drop shadows. In Light Mode, cards sit on `surface-container-lowest` (`#FFFFFF`) over `surface` (`#F9F9FF`) with `1px` `outline-variant` borders. Floating overlays—such as the Notification Dropdown, Contextual Action Menus, and Real-Time Toasts—use a subtle ambient shadow paired with a `1px` border so they separate cleanly from underlying content in both Light and Dark modes.

## Shapes

Corners are clean, structured, and approachable: `8px` (`DEFAULT`) for buttons, inputs, and notification rows; `12px` (`md`) for cards, dropdown panels, and toasts; `6px` (`sm`) for badges and checkboxes; and `9999px` (`full`) for unread dots, avatars, and status pills.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp, purposeful, and honours `prefers-reduced-motion`. Interactive hover and toggle transitions complete in `120ms`. Dropdowns and real-time toast notifications enter with a `200ms` decelerating slide-and-fade (`transform` and `opacity` only) and exit in `150ms`. No decorative pulsing or looping animations are used; only active WebSocket synchronization uses a subtle, accessible spinner.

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

- **Tone:** Direct, calm, and actionable. State what happened, which social account or campaign is affected, and the exact next action.
- **Capitalisation:** Sentence case for notification descriptions, settings labels, and helper copy; Title Case for navigation items, page titles, and action buttons (`Retry Publishing`, `Reconnect Account`, `Review Post`).
- **Time & Counts:** Relative timestamps (`Just now`, `4m ago`, `2h ago`, `Yesterday at 4:15 PM`) with exact organization-timezone tooltips on hover. Unread badges cap at `99+`.
- **Permission & Retention Clarity:** Never expose unauthorized resources. Clearly state that in-app notifications are retained for `90 days` while organization audit logs and original posts/campaigns remain separate.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Toast** → `@components/toast.html` — `toast-success`
- **Toggle** → `@components/toggle.html` — `toggle-standard`, `toggle-label`, `toggle-description`
