# DESIGN.md — Tonne Studio Design System Specification 🌿

> **Tonne Studio** follows a soft, minimal, organic **Sage Green Pastel Design System**. It eliminates visual noise (no borders, no drop shadows, no neon gradients) and establishes hierarchy using multi-layered nested cards, generous spacing, and custom HSL color tokens.

---

## 🎨 1. Core Color System (Palette Tokens)

### Color Palette Definitions

```css
:root {
  /* Sage Green Tonal Scale */
  --sage-50:  #F4F7EE; /* Lightest tint - Input focus & Level 3 card */
  --sage-100: #E8EEE0; /* Main app background (Light Mode) */
  --sage-200: #DCE5D0; /* Card level 1 & Sidebar background */
  --sage-300: #C8D4B8; /* Scrollbar & subtle accents */
  --sage-400: #A8BC94; /* Secondary muted elements */
  --sage-500: #7A9660; /* Muted text & platform badges */
  --sage-600: #5C7A44; /* Darker sage accent */
  --sage-700: #46543A; /* Primary brand text & primary button */
  --sage-800: #3A4530; /* Primary hover & deep heading */
  --sage-900: #2E3726; /* Darkest sage */

  /* Warm Cream Accent */
  --cream:    #F3ECD2; /* Active nav background, stat icon background */
  --cream-dk: #E8DFC0; /* Cream hover state */
  
  /* Semantic Status Colors (Pastel) */
  --color-primary:       var(--sage-700);
  --color-primary-hover: var(--sage-800);
  --color-accent:        var(--cream);
  --color-accent-hover:  var(--cream-dk);
  --color-success:       #5B8C3E;
  --color-danger:        #C4584A;
  --color-warning:       #C49A3C;
  --color-info:          #5A8A8A;
}
```

### Theme Mappings

- **Light Theme (Default)**:
  - `--bg-main`: `#E8EEE0` (Sage-100)
  - `--bg-card`: `#DCE5D0` (Sage-200)
  - `--bg-card-inner`: `#F4F7EE` (Sage-50)
  - `--bg-input`: `#EFF3E6`
  - `--text-main`: `#46543A` (Sage-700)
  - `--text-muted`: `#7A9660` (Sage-500)

- **Dark Theme (Soft Forest)**:
  - `--bg-main`: `#272C22` (Muted Forest)
  - `--bg-card`: `#313729`
  - `--bg-card-inner`: `#3A4132`
  - `--bg-input`: `#3A4132`
  - `--text-main`: `#CDD5C4`
  - `--text-muted`: `#8A9A7A`

---

## 🔤 2. Typography & Hierarchy

### Typefaces
- **Primary Body & UI**: `Inter`, system-ui, -apple-system, sans-serif
- **Monospace (Data / Time / Code)**: `JetBrains Mono`, monospace

### Clamp Responsive Typography Scale
```css
--fs-xs:   clamp(0.7rem, 0.65rem + 0.25vw, 0.75rem);
--fs-sm:   clamp(0.8rem, 0.75rem + 0.25vw, 0.85rem);
--fs-base: clamp(0.85rem, 0.8rem + 0.25vw, 0.95rem);
--fs-lg:   clamp(0.95rem, 0.9rem + 0.25vw, 1.05rem);
--fs-xl:   clamp(1.1rem, 1rem + 0.5vw, 1.25rem);
--fs-2xl:  clamp(1.3rem, 1.1rem + 0.8vw, 1.6rem);
```

### Text Styling Rules
- **Headings**: `letter-spacing: -0.03em` for tight, editorial feel.
- **Input Labels / Badges**: `letter-spacing: 0.03em`, `text-transform: uppercase`, `font-weight: 600`.
- **Rendering**: `text-rendering: optimizeLegibility`.

---

## 📐 3. Layout, Spacing & Depth Rules

### Strict Design Guidelines
1. **Zero Border Policy**: Never use `border: 1px solid ...` for cards or containers. Hierarchy is strictly created via color shade differences.
2. **Zero Box Shadow Policy**: No drop shadows (`box-shadow: none`).
3. **No Gradients**: Avoid bright multi-color gradients or neon glow effects. Keep colors flat, muted, and pastel.
4. **Nested Card Depth**:
   - `Layer 0 (App Canvas)`: `--bg-main` (`#E8EEE0`)
   - `Layer 1 (Card)`: `--bg-card` (`#DCE5D0`)
   - `Layer 2 (Sub-card / Section)`: `--bg-card-inner` (`#F4F7EE`)
   - `Layer 3 (Input / Field)`: `--bg-input` (`#EFF3E6`)

### Corner Radius System
- **Cards (Level 1)**: `border-radius: 20px` (`var(--radius-xl)`)
- **Sub-cards (Level 2)**: `border-radius: 16px` (`var(--radius-lg)`)
- **Inputs & Buttons**: `border-radius: 14px`
- **Badges & Progress Bars**: `border-radius: 9999px` (`var(--radius-full)`)

---

## 🧩 4. Components Specification

### A. Combined Input + Button Form
Forms join the input and button into a seamless rounded unit:
```css
.downloader-form .input-field {
  border-radius: 14px 0 0 14px;
}
.downloader-form .btn {
  border-radius: 0 14px 14px 0;
}
```

### B. Progress Bar
Ultra-thin 4px bar with fully rounded ends:
```css
.progress-container {
  height: 4px;
  background-color: var(--bg-input);
  border-radius: var(--radius-full);
}
.progress-bar {
  background-color: var(--color-primary);
  border-radius: var(--radius-full);
}
```

### C. Icon System
- **Style**: Outline only (FontAwesome `fa-regular` or Lucide equivalent).
- **Rule**: Never use filled solid icons for navigation or action controls.

---

## ⚡ 5. Motion & Micro-Interactions

### Transitions Easing
- **Primary Curve**: `cubic-bezier(0.16, 1, 0.3, 1)` (Ultra-smooth deceleration).

### Micro-Interactions
- **Navigation Item Hover**: `transform: translateX(2px)` + icon `scale(1.1)`.
- **Logo Hover**: `transform: rotate(-8deg) scale(1.05)`.
- **Card Hover**: `transform: translateY(-2px)`.
- **Button Hover**: Soft overlay via `.btn::after` with `opacity: 0.06`.
- **Toast Entrance**: `keyframes toastIn`: `translateY(16px) scale(0.96)` → `translateY(0) scale(1)`.
