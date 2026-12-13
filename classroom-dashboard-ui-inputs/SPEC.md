# Prompt: Build a Google Classroom–style dashboard (React + Vite)

You are an expert frontend engineer. Build a pixel-faithful clone of the **Google Classroom home page (class cards grid)** using **React + Vite**. Reference: open https://classroom.google.com (or search "Google Classroom home page") and match the look, spacing, hover and responsive behaviour as closely as possible. This is UI only: no backend, no auth, no real data.

## Tech
- Vite + React (JavaScript or TypeScript), plain CSS (CSS modules or one `styles.css`). No UI library required.
- Icons: `@mui/icons-material` or `react-icons` (Material outline style).
- Font: `Google Sans` fallback `Roboto, Arial, sans-serif` (load Roboto + Product Sans-like "Google Sans" alternative from Google Fonts).
- Fully responsive (mobile, tablet, desktop).

## Layout
1. **Top bar** (64px, white, 1px bottom border `#dadce0`, sticky)
   - Left: hamburger icon (toggles sidebar), Classroom logo (green icon) + text "Classroom" (22px, `#5f6368`).
   - Right: `+` icon button, 9-dot apps grid icon button, circular user avatar (32px, placeholder initial).
2. **Left sidebar** (width 280px, collapsible; becomes overlay drawer on mobile)
   - Items: Home, Calendar, then divider, **Teaching** (expandable) with sub-items **To review** and the class list (each with a colored circle showing the first letter), then **Enrolled**, **Archived classes**, **Settings**.
   - Active item: light blue pill background `#e8f0fe`, text `#1967d2`, rounded right side (`0 25px 25px 0`).
   - Hover: `#f1f3f4`.
3. **Main content**: padding 24px, light background `#fff`, cards in a responsive CSS grid.

## Class cards
Grid: `grid-template-columns: repeat(auto-fill, 300px); gap: 24px;` (single column full-width on small screens).

Each card (300px wide, ~ 290px tall, `border: 1px solid #dadce0`, `border-radius: 8px`, white background, `overflow: hidden`, hover → `box-shadow: 0 1px 2px rgba(60,64,67,.3), 0 2px 6px 2px rgba(60,64,67,.15)`):
- **Banner (top, 100px tall)**: solid color or background image slot, white text:
  - Class title (22px, weight 500, ellipsis, clickable, underline on hover).
  - Section line under it (14px) – leave a short placeholder like "Section".
  - Teacher/owner name (12px) at the bottom of the banner.
  - Three-dot (vertical `⋮`) menu icon button at top-right, white, with a small dropdown (Move, Copy link, Edit, Unenroll – non-functional).
- **Circular avatar** (72px, white 2px ring) overlapping the banner's bottom-right edge, containing a placeholder image (`<img>` with src from config, fallback initial letter).
- **Body**: small caps grey text "THIS WEEK" / "No work due" (12px `#5f6368`) with 1–2 placeholder lines of text.
- **Footer** (bottom, `border-top: 1px solid #dadce0`, right aligned): two icon buttons, "trending up" (activity) and "folder" outline, grey `#5f6368`, hover circle background.

### Banner background (IMPORTANT – image slots)
I will add the real images myself later. Each card must read its banner image from a data file and fall back to a solid color when the image is missing:
```js
// src/data/classes.js
export const classes = [
  { id: 1, title: "Admin Dharohar",    section: "", owner: "", color: "#1967d2", banner: "", avatar: "" },
  { id: 2, title: "Ignus Dharohar",    section: "", owner: "", color: "#e52592", banner: "", avatar: "" },
  { id: 3, title: "Prometeo Dharohar", section: "", owner: "", color: "#1e8e3e", banner: "", avatar: "" },
  { id: 4, title: "TEDx Dharohar",     section: "", owner: "", color: "#e8710a", banner: "", avatar: "" },
  { id: 5, title: "RAID",              section: "", owner: "", color: "#129eaf", banner: "", avatar: "" },
  { id: 6, title: "DevlUp Labs",       section: "", owner: "", color: "#9334e6", banner: "", avatar: "" },
  { id: 7, title: "SWC Dharohar",      section: "", owner: "", color: "#5f6368", banner: "", avatar: "" },
];
```
- If `banner` is set: `background-image: url(banner)`, `background-size: cover`, plus a subtle dark gradient overlay so white text stays readable. Otherwise use `color`.
- If `avatar` is empty, show a circle with the first letter of the title.
- Put image files in `src/assets/` or `public/` so I can just drop them in and paste the path.

## Behaviour
- Hamburger toggles sidebar; on mobile the sidebar is an overlay with a dim backdrop.
- Clicking a sidebar class item or card title scrolls/highlights nothing special (or navigates to a simple placeholder page using `react-router` – optional).
- Three-dot menu opens/closes on click and closes on outside click.
- Smooth transitions (150–200ms) on hover, sidebar collapse and shadows.

## Structure
```
src/
  components/ Header.jsx  Sidebar.jsx  ClassCard.jsx  ClassGrid.jsx
  data/classes.js
  App.jsx  main.jsx  styles.css
```

## Deliverables
- Complete working code, runnable with `npm install && npm run dev`.
- Short README explaining how to replace banner/avatar images and edit class names.
- Do not add extra features, fake data beyond the 7 cards above, or change the card names.
