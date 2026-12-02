---
name: visual-identity
description: Defines the primary and secondary color palette, typography (Geist + Fraunces + Geist Mono), and Light/Dark mode design tokens for HTML documentation and PowerPoint (.pptx) presentations. Use whenever generating HTML docs, dashboards, or PPTX slide decks.
---

# Visual Identity & Design System

## 1. Aesthetic Direction
**Editorial Científico & Tecnológico**: Combines the rigor and clarity of modern technical documentation (`Geist`) with the warmth and editorial authority of high-contrast serif highlights (`Fraunces`), anchored by a deep slate/navy primary palette and warm terracotta/amber secondary accents.

## 2. Color Palette

### Light Mode (Default — Documentation & Standard Slides)
| Role | Token | HEX | RGB | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Primary** | `--color-primary` | `#0F172A` | `15, 23, 42` | Main headings, primary buttons, dark headers |
| **Primary Soft** | `--color-primary-soft` | `#1E293B` | `30, 41, 59` | Subheadings, secondary structural blocks |
| **Secondary (Accent)** | `--color-secondary` | `#C2410C` | `194, 65, 12` | Editorial highlights, Fraunces callouts, KPIs |
| **Secondary Soft** | `--color-secondary-soft` | `#D97706` | `217, 119, 6` | Warm highlights, chart accents, badges |
| **Tertiary (Tech/Data)** | `--color-tertiary` | `#0F766E` | `15, 118, 110` | Links, technical badges, secondary data series |
| **Background** | `--bg-page` | `#FAF9F6` | `250, 249, 246` | Warm off-white/paper canvas |
| **Surface / Card** | `--bg-surface` | `#FFFFFF` | `255, 255, 255` | Cards, tables, elevated containers |
| **Text Primary** | `--text-primary` | `#0F172A` | `15, 23, 42` | Body copy, primary labels |
| **Text Muted** | `--text-muted` | `#475569` | `71, 85, 105` | Captions, metadata, secondary text |
| **Border** | `--border-subtle` | `#E2E8F0` | `226, 232, 240` | Dividers, card borders, table rules |

### Dark Mode (Impact Slides & Dark HTML Toggle)
| Role | Token | HEX | RGB | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Primary** | `--color-primary` | `#F8FAFC` | `248, 250, 252` | Main headings, high-contrast text |
| **Secondary (Accent)** | `--color-secondary` | `#FB923C` | `251, 146, 60` | Editorial highlights, Fraunces callouts, KPIs |
| **Tertiary (Tech/Data)** | `--color-tertiary` | `#2DD4BF` | `45, 212, 191` | Links, technical badges, secondary data series |
| **Background** | `--bg-page` | `#0B1120` | `11, 17, 32` | Deep midnight slate canvas |
| **Surface / Card** | `--bg-surface` | `#1E293B` | `30, 41, 59` | Cards, elevated containers |
| **Text Primary** | `--text-primary` | `#F1F5F9` | `241, 245, 249` | Body copy |
| **Text Muted** | `--text-muted` | `#94A3B8` | `148, 163, 184` | Captions, metadata |
| **Border** | `--border-subtle` | `#334155` | `51, 65, 85` | Dividers, card borders |

## 3. Typography

| Role | Web / HTML Font | PPTX Primary | PPTX Fallback | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Display / Highlight** | `Fraunces` | `Fraunces` | `Georgia` | Slide titles, H1/H2, pull quotes, KPI numbers |
| **Body / UI** | `Geist` | `Geist` | `Segoe UI` | Body text, subtitles, tables, bullet points |
| **Code / Mono** | `Geist Mono` | `Geist Mono` | `Consolas` | Code blocks, metrics, file paths, IDs |

### Typographic Rules
- Use **Fraunces** (weights `600`–`700`, optical size `opsz`) for main titles, editorial callouts, and key metrics.
- Use **Geist** (weights `400`, `500`, `600`) for all body copy, navigation, and UI elements.
- Maintain WCAG AA contrast ($\ge 4.5:1$ for body text, $\ge 3:1$ for large display text).

## 4. Assets
- **HTML/CSS**: Import [tokens.css](file:///C:/Users/linde/.gemini/config/skills/visual-identity/assets/tokens.css) for ready-to-use CSS variables and Google Fonts imports.
- **PowerPoint (`python-pptx`)**: Import [pptx_theme.py](file:///C:/Users/linde/.gemini/config/skills/visual-identity/assets/pptx_theme.py) for `RGBColor` constants and font helpers.
