---
name: "SocialPilot Editorial SaaS Design System"
description: "Warm Ivory light theme and Warm Charcoal dark theme editorial SaaS design system for SocialPilot, pairing Playfair Display headings with Inter operational UI."
---

## Overview

SocialPilot is a multi-tenant Social Media Scheduler and Campaign Management Platform designed with a refined, editorial SaaS aesthetic. Rather than relying on generic blue-gradient templates or loud decorative chrome, the system pairs spacious, tactile surfaces—Warm Ivory (`#F4F0E6`) in light mode and Warm Charcoal (`#24231F`) in dark mode—with crisp hairline borders, generous whitespace, and authoritative **Playfair Display** typography alongside **Inter** for operational clarity.

- **Brand Personality:** Editorial, trustworthy, calm, structured, and modern.
- **Target Audience:** Organization owners, marketing leads, content creators, and business teams managing authorized social media accounts and multi-channel campaigns.
- **Design Style:** Editorial Minimalism & Modern SaaS Craft — crisp 1px borders, tonal surface hierarchy, subtle elevation, and authentic product interface previews.

## Colors

The palette balances warm, paper-like neutrals with deep charcoal anchors and muted bronze/sand accents. Light mode uses Warm Ivory (`#F4F0E6`) as the canvas with pure white (`#FFFFFF`) elevated cards and headers; Dark mode uses Warm Charcoal (`#24231F`) with elevated `#302E28` cards and deep `#171612` surfaces.

- **Primary & On-Primary:** Deep charcoal (`#25241E`) with crisp white text (`#FFFFFF`) in light mode; warm sand gold (`#D0AC80`) with deep charcoal text (`#1E1D19`) in dark mode.
- **Accent:** Muted bronze (`#705B44`) in light mode; warm sand (`#D0AC80`) in dark mode, used sparingly for editorial highlights, active indicators, and key links.
- **Surfaces & Borders:** Warm Ivory (`#F4F0E6`) / Warm Charcoal (`#24231F`) main backgrounds, crisp `#D8D1C4` / `#454139` hairline borders, and `#1E1D18` / `#171612` dark charcoal structural anchors for footers and high-contrast sections.
- **Semantic Status:** Muted, accessible status colors for publishing outcomes (scheduled, published, pending approval, failed) without neon saturation.

```yaml
colors:
  success: "#2E6F40"
  on-success: "#FFFFFF"
  warning: "#9A6700"
  on-warning: "#FFFFFF"
  error: "#B3261E"
  on-error: "#FFFFFF"
  light:
    surface: "#F4F0E6"
    on-surface: "#25241E"
    on-surface-variant: "#6C675D"
    surface-container: "#FFFFFF"
    on-surface-container: "#25241E"
    surface-header: "#FFFFFF"
    surface-dark: "#1E1D18"
    on-surface-dark: "#F4EFE4"
    on-surface-dark-variant: "#B8B0A3"
    primary: "#25241E"
    on-primary: "#FFFFFF"
    accent: "#705B44"
    on-accent: "#FFFFFF"
    outline: "#D8D1C4"
    outline-subtle: "#EAE4D7"
  dark:
    surface: "#24231F"
    on-surface: "#F4EFE4"
    on-surface-variant: "#B8B0A3"
    surface-container: "#302E28"
    on-surface-container: "#F4EFE4"
    surface-header: "#1E1D19"
    surface-dark: "#171612"
    on-surface-dark: "#F4EFE4"
    on-surface-dark-variant: "#B8B0A3"
    primary: "#D0AC80"
    on-primary: "#1E1D19"
    accent: "#D0AC80"
    on-accent: "#1E1D19"
    outline: "#454139"
    outline-subtle: "#38352E"
```

## Typography

SocialPilot pairs **Playfair Display** for major editorial headings with **Inter** for navigation, body copy, buttons, metadata, and operational UI previews. Every display or headline level above `32px` includes a corresponding `-mobile` token.

Icons: Lucide

```yaml
typography:
  display-xl:
    fontFamily: "Playfair Display"
    fontSize: 56px
    fontWeight: 600
    lineHeight: 64px
    letterSpacing: -0.02em
  display-xl-mobile:
    fontFamily: "Playfair Display"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.015em
  display-lg:
    fontFamily: "Playfair Display"
    fontSize: 44px
    fontWeight: 600
    lineHeight: 52px
    letterSpacing: -0.015em
  display-lg-mobile:
    fontFamily: "Playfair Display"
    fontSize: 30px
    fontWeight: 600
    lineHeight: 36px
    letterSpacing: -0.01em
  headline-lg:
    fontFamily: "Playfair Display"
    fontSize: 34px
    fontWeight: 600
    lineHeight: 42px
    letterSpacing: -0.01em
  headline-lg-mobile:
    fontFamily: "Playfair Display"
    fontSize: 26px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: "Playfair Display"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.005em
  title-lg:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.01em
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.005em
  body-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 28px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.02em
```

## Layout & Spacing

The public website uses a **Fixed-Max-Width Grid** (`max-w-7xl`, 1280px) on desktop and tablet, and a **Fluid Grid** on mobile (`390px` viewport with `20px` horizontal page margins). A consistent `4px`/`8px` spacing scale keeps cards, section rhythms, and product mockups aligned.

- **Section Rhythm:** Generous vertical breathing room (`64px`–`96px` on desktop, `48px` on mobile) separates editorial narratives from product UI previews.
- **Responsive Reflow:** Multi-column editorial grids (12-col or 3-col) collapse cleanly to single-column stacks on mobile; sticky top navigation collapses into a clean mobile drawer.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section-sm: 48px
  section-md: 64px
  section-lg: 96px
  page-margin: 24px
  page-margin-mobile: 20px
```

## Elevation & Depth

Depth is conveyed through **tonal surface layering** and **crisp 1px hairline borders** (`#D8D1C4` in light mode, `#454139` in dark mode) rather than heavy drop shadows or glassmorphic blurs. Product UI mockups use subtle, diffused warm ambient shadows to lift them cleanly off the Warm Ivory or Warm Charcoal canvas.

## Shapes

The shape language is **architectural and refined**: gently rounded corners (`8px`–`12px`) for cards and product frames, `6px`–`8px` for buttons and inputs, and `9999px` pill radii reserved for compact status indicators and theme switcher pills.

```yaml
rounded:
  xs: 4px
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Motion is subtle, purposeful, and respects `prefers-reduced-motion`. Interactive controls respond within `150ms`; accordions, drawers, and theme transitions settle smoothly within `250ms`. No continuous loops, bouncing badges, or heavy parallax.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 250ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  accordion-expand:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone of Voice:** Clear, grounded, editorial, and transparent. Explain what SocialPilot actually does without hype, buzzwords ("seamlessly", "reimagine", "revolutionary"), or unverified claims.
- **Capitalisation:** Sentence case for body copy, feature descriptions, and FAQ answers; Title Case for navigation items, primary headings, and CTA buttons.
- **Accuracy & Restraint:** Never invent customer statistics, testimonials, pricing tiers, or security certifications. Treat all dashboard and analytics previews as illustrative demonstration content.
- **Action Labels:** Specific, outcome-oriented verbs (`Get Started`, `Create Your Organization`, `Explore Features`, `Sign In`, `View All FAQs`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Accordion** → `@components/accordion.html` — `accordion-single`, `accordion-group`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
