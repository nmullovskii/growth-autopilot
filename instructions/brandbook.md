<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# create brandbook.md file instruction which has the ulimate design instruction to make the UI look like a top 1% of the best designs ever, optimising for a look of Spotify or Revolut or OpenAI etc

Below is the content for `brandbook.md` that you can drop straight into your repo and ask Codex/agents to follow when generating UI.

***

# Brandbook

This document defines the **visual and interaction language** for the Growth Autopilot platform. It is inspired by the cohesion of Spotify’s Encore system, Revolut’s sleek fintech UI, and OpenAI’s conversational simplicity, adapted for a growth‑automation product.[^1][^2][^3][^4][^5][^6][^7]

Use this as the single source of truth for:

- Design tokens (colors, typography, spacing, radii, shadows).
- Layout patterns and component shapes.
- Motion, micro‑interactions, and data visualization.
- Accessibility and responsiveness.

When in doubt: **remove, simplify, clarify.**

***

## 1. Brand essence

### 1.1 Personality

The product should feel:

- **Confident, not loud** – like a trading terminal designed for humans, not a marketing gimmick.
- **Calmly intelligent** – reflects that an orchestration “brain” is working for you in the background.
- **Precise and data‑driven** – every screen makes metrics and impact obvious (inspired by fintech like Revolut).[^2][^6]
- **Conversational and helpful** – language and flows feel like a smart copilot, similar to OpenAI’s app experiences.[^4][^7]

Tone of voice:

- Clear, friendly, never cute or jokey.
- Prefer verbs that set realistic expectations: “optimize”, “recommend”, “simulate” over “magic”, “guarantee”.[^8][^4]


### 1.2 Design principles

Every screen and component must adhere to these principles (adapted from Spotify Encore, Revolut, and OpenAI’s design guidelines):[^5][^7][^1][^2][^4]

1. **Simple** – minimum UI needed for the task; no decorative clutter.
2. **Modular \& scalable** – components and layouts must compose cleanly across web and future native surfaces (Spotify Encore approach).[^1][^5]
3. **Intelligent** – hierarchy emphasizes AI recommendations, insights, and next best action.
4. **Conversational** – microcopy aligns with how users naturally speak (“Get 1,000 new users”, not “Configure acquisition pipeline”).[^7][^4]
5. **Consistent** – same tokens, spacing, and component patterns everywhere.
6. **Accessible** – meet or exceed WCAG AA for contrast and interaction; keyboard and screen‑reader friendly.[^4][^7]

***

## 2. Design tokens

All styling must be expressed through tokens so code and design remain in sync, similar to how Spotify’s Encore uses design tokens for foundation.[^9][^5][^1]

### 2.1 Color

We use a **deep, atmospheric fintech theme**: dark neutrals as a canvas, bright but disciplined accents (inspired by Revolut‑like UI kits).[^6]

#### Palette (token names)

- **Neutrals**
    - `color.bg.body` – `#050509` (near‑black, main app background).
    - `color.bg.surface` – `#0B0B12` (cards, panels).
    - `color.bg.surfaceAlt` – `#11111A` (secondary surfaces, sidebars).
    - `color.border.subtle` – `#1D1D28`.
    - `color.border.strong` – `#29293A`.
    - `color.text.primary` – `#FFFFFF`.
    - `color.text.secondary` – `#A5A5C0`.
    - `color.text.muted` – `#6C6C85`.
- **Brand accent**
    - `color.brand.primary` – `#5C7CFF` (electric indigo).
    - `color.brand.primarySoft` – `rgba(92, 124, 255, 0.16)` (backgrounds, badges).
    - `color.brand.gradientStart` – `#5C7CFF`.
    - `color.brand.gradientEnd` – `#9C5CFF`.
    - **Usage:** gradients on key CTAs, metrics chips, hero elements; subtle, never full‑background wash.
- **Semantic**
    - `color.success` – `#3BD179`.
    - `color.warning` – `#FFB74D`.
    - `color.danger` – `#FF5C7A`.
    - `color.info` – `#4AC9FF`.
    - Subtle backgrounds: `color.successSoft`, `color.warningSoft`, etc. = semantic color @ 10–15% alpha on dark bg.

Guidelines:

- Dark mode is **default**.
- Use gradients sparingly: mostly for *primary* CTAs, hero metrics, and important charts.
- Keep backgrounds mostly solid and low‑contrast for legibility.


### 2.2 Typography

Aim for a Spotify/OpenAI‑like modern grotesk: clean, neutral, highly legible.[^5][^4]

- Primary font: **“Inter”** (or similar: SF Pro / Satoshi / Circular‑like).
- Fallback stack: `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`.

Tokens:

- `font.family.base` – `"Inter", system-ui, sans-serif`.
- `font.size.xs` – 11–12 px (helper text, badges).
- `font.size.sm` – 13–14 px (labels, table text).
- `font.size.md` – 15–16 px (body).
- `font.size.lg` – 18 px (section titles).
- `font.size.xl` – 22–24 px (page titles).
- `font.weight.regular` – 400.
- `font.weight.medium` – 500.
- `font.weight.semibold` – 600.
- `font.weight.bold` – 700.

Hierarchy rules:

- One **primary heading** per page (H1), size `xl`, weight `semibold`.
- Section headings (H2/H3) use `lg` / `md`, weight `semibold`.
- Body text always uses `md` or `sm`, weight `regular`.
- Never mix more than **three font sizes** on a single view.


### 2.3 Spacing \& radii

Use a Spotify‑style tokenized foundation for spacing and radii.[^1][^5]

- Spacing scale:
    - `space.0` – 0
    - `space.1` – 4px
    - `space.2` – 8px
    - `space.3` – 12px
    - `space.4` – 16px
    - `space.5` – 24px
    - `space.6` – 32px
    - `space.7` – 40px
- Border radius:
    - `radius.sm` – 4px (chips, input corners).
    - `radius.md` – 8px (cards, modals).
    - `radius.lg` – 16px (hero blocks, highlighted panels).

Use consistent spacing: 16px baseline between items, 24–32px between sections.

### 2.4 Shadows \& depth

- `shadow.soft` – very subtle shadow for cards:
    - `0 18px 45px rgba(0, 0, 0, 0.45)` on dark background.
- `shadow.focus` – glowy outline for focus states:
    - `0 0 0 1px color.brand.primary`, plus soft outer glow `0 0 0 4px color.brand.primarySoft`.

Avoid heavy drop shadows; depth comes from contrast, layering, and subtle blur.

***

## 3. Layout \& structure

We target a Spotify/Revolut‑grade layout—structured, minimal, and responsive.[^10][^3][^6]

### 3.1 Grid

- **Desktop:** 12‑column grid, 80–112px side padding, 24px column gutters.
- **Tablet:** 8 columns, 24px padding.
- **Mobile:** single column; side padding 16px.

Breakpoints:

- `sm`: up to 768px
- `md`: 769–1024px
- `lg`: 1025–1440px
- `xl`: 1441px and above

Rules:

- Main content constrained to max‑width ~1200px for readability.
- On desktop, use a **left navigation rail** plus **top bar** (similar to Spotify app + Revolut dashboard).[^6][^5]


### 3.2 Layout patterns

- **Shell**:
    - Left sidebar: logo, nav sections, workspace switcher.
    - Top bar: page title, search, account menu, key global metrics.
- **Page composition**:
    - Hero/top strip: key metric(s) and primary call‑to‑action.
    - Below: two‑column layout:
        - Left: main controls/forms/workflow builder.
        - Right: contextual information (insights, help, previews).

Consistent patterns reduce cognitive load and align with “modular and scalable solutions” principle Revolut uses.[^2]

***

## 4. Components

### 4.1 Buttons

Tokenized button styles:

- **Primary button** (`btn.primary`):
    - Background: `linear-gradient(135deg, color.brand.gradientStart, color.brand.gradientEnd)`.
    - Text: `color.text.primary`.
    - Radius: `radius.md`.
    - Padding: `space.3` vertical, `space.5` horizontal.
    - Hover: slightly brighten gradient, add `shadow.soft`.
    - Disabled: desaturated gradient, 50% opacity, no shadow.
- **Secondary button** (`btn.secondary`):
    - Background: `color.bg.surfaceAlt`.
    - Border: `1px solid color.border.subtle`.
    - Text: `color.text.secondary`.
- **Ghost button** (`btn.ghost`):
    - Background: transparent.
    - Text: `color.text.secondary`.
    - On hover: background `color.brand.primarySoft`.

Guidelines:

- One primary action per view.
- Never use more than three button styles in a single section.


### 4.2 Navigation

- Left nav:
    - Narrow rail with logo and collapse icon.
    - Group items: “Overview”, “Playbooks”, “Agents”, “Analytics”, “Billing”.
    - Active item: pill highlight with `color.brand.primarySoft` background and left bar accent.
- Top nav:
    - Page title left.
    - Right: search, notifications, user avatar.

Focus on clarity and hierarchy; labels must be explicit (e.g., “My Playbooks”, not “Workflows”).[^2][^4]

### 4.3 Cards and panels

- Cards:
    - Background: `color.bg.surface`.
    - Radius: `radius.md`.
    - Padding: `space.4`.
    - Optional top border in `color.brand.primarySoft` for emphasis.

Use cards for:

- Metric summaries (spend, installs, CPA).
- Agent previews (name, slot, performance badge).
- Playbook suggestions.


### 4.4 Forms \& inputs

- Inputs:
    - Background: `color.bg.surfaceAlt`.
    - Border: `1px solid color.border.subtle`.
    - Radius: `radius.sm`.
    - Text: `color.text.primary`.
    - Placeholder: `color.text.muted`.
    - Focus: border `color.brand.primary` and `shadow.focus`.

Labels always above the field, in `font.size.sm`, `color.text.secondary`.

### 4.5 Tables

Tables are critical for agent performance and logs:

- Alternating row background: subtle (surface vs surfaceAlt).
- Sticky header with `color.bg.surfaceAlt`.
- Lines: `color.border.subtle`.
- Rightmost column reserved for actions (view, pause, etc.).

Always align metrics right so numbers scan like dashboards.

***

## 5. Motion \& micro‑interactions

We follow modern, restrained motion similar to Spotify and OpenAI: only where it adds meaning.[^11][^4][^5]

- Duration tokens:
    - `motion.fast` – 120ms (hover, tap).
    - `motion.normal` – 180ms (modals, dropdowns).
    - `motion.slow` – 280ms (page transitions).
- Easing:
    - Enter: `cubic-bezier(0.16, 1, 0.3, 1)` (standard “ease out”).
    - Exit: `cubic-bezier(0.7, 0, 0.84, 0)` (snappy “ease in”).

Patterns:

- Hover: small scale (1.01) and shadow on cards and primary buttons.
- Transitions between steps (wizard UIs): subtle slide/fade.
- Charts animate in once per load; no continuous distracting motion.

***

## 6. Data visualization

This product is about growth; charts must be **clean, high‑contrast, and comparable**.

- Background: `color.bg.surface`.
- Axes/grid:
    - Grid lines: `rgba(255, 255, 255, 0.08)`.
    - Axis labels: `color.text.muted`.
- Primary series:
    - Line: `color.brand.primary`.
    - Fill (if area): gradient from `color.brand.primary` to transparent.
- Secondary series:
    - Use semantic colors: success for installs, danger for churn, info for experiments.

Guidelines:

- No more than 2–3 series on a single chart.
- Annotations for important events (e.g., “Playbook change”, “Agent swap”).
- All charts must have clear units and time ranges.

***

## 7. Imagery, icons, and illustrations

- Icons:
    - Use a single icon set (phosphor, lucide, or custom) in outline style.
    - Stroke width consistent, no filled icons mixed with outlines in the same context.
- Illustrations:
    - Minimal use; if present, use abstract, gradient‑based shapes that echo brand colors, not stock characters.

No photography in core product UI; keep focus on data and flows.

***

## 8. Accessibility \& internationalization

We align with “Accessible” principle from OpenAI’s guidelines and general best practice.[^11][^7][^4]

- Color contrast:
    - Use tools to ensure at least **AA** contrast (4.5:1 for text).
    - Avoid low‑contrast text on gradient backgrounds.
- Keyboard:
    - All interactive elements must be reachable via Tab.
    - Visible focus state using `shadow.focus`.
- Screen reader:

```
- Landmarks: `<main>`, `<nav>`, `<header>`, `<footer>` correctly used.  
```

    - Important metrics labelled with `aria-label` describing time range and unit.
- Localization:
    - Support at least EN + future EU locales.
    - Avoid narrow layouts that break when text expands by 30–40%.

***

## 9. Implementation guidance for Codex

When generating UI code:

1. **Always use tokens**, never hardcoded values.
    - Colors: `var(--color-bg-body)`, `var(--color-brand-primary)`, etc.
    - Spacing: `var(--space-4)`, etc.
    - Radii: `var(--radius-md)`.
2. **Use the layout shell**:
    - If building a full page, include sidebar + top bar; reserve hero space for key metrics or primary action.
3. **Respect hierarchy**:
    - One main H1 per page (`font.size.xl`, `semibold`).
    - Buttons: only one `btn.primary` per main section.
4. **Default to dark mode** using the palette above; ensure light mode (if added later) uses the same token structure with different values.
5. **Write microcopy in simple, direct language** aligned with user goals (“Get more users”, “Launch playbook”) rather than internal jargon.[^4][^2]
6. **Treat AI as part of the UX**:
    - Clearly label suggestions (“Suggested by Autopilot”).
    - Use subtle emphasis (icon + color.brand.primarySoft background) to highlight AI recommendations, not full‑width banners.

By following this brandbook, generated interfaces should feel as cohesive and premium as the best modern products in fintech and AI, while remaining aligned with the functional and regulatory constraints of a growth‑orchestration platform.
<span style="display:none">[^12][^13][^14][^15]</span>

<div align="center">⁂</div>

[^1]: https://www.designsystems.com/how-spotifys-design-system-goes-beyond-platforms/

[^2]: https://www.revolut.com/blog/post/our-top-5-design-principles-at-revolut/

[^3]: https://www.systemdesignhandbook.com/guides/spotify-design-system/

[^4]: https://developers.openai.com/apps-sdk/concepts/design-guidelines/

[^5]: https://spotify.design/article/reimagining-design-systems-at-spotify

[^6]: https://getdesign.md/revolut/design-md

[^7]: https://developers.openai.com/apps-sdk/concepts/ux-principles

[^8]: https://www.productmanagement.ai/p/openais-product-lead-reveals-the

[^9]: https://www.intodesignsystems.com/blog/how-spotify-design-system-ai-ready

[^10]: https://uxplanet.org/revolut-assignment-ux-study-version-1-8cbe7a78c67

[^11]: https://community.openai.com/t/ux-in-ai-products-from-past-experience-to-future-design-responsibility/1371273

[^12]: https://developer.revolut.com/assets/oba/Revolut-Open-Banking-guidelines.pdf

[^13]: https://newsletter.systemdesign.one/p/spotify-system-design

[^14]: https://www.figma.com/community/file/1372290114400007730/revolut-free-ui-kit-by-marvilo

[^15]: https://www.youtube.com/watch?v=j4gdMHYfHaE

