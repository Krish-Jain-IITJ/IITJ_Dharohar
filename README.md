# IITJ Dharohar Dashboard

A responsive IITJ Dharohar dashboard inspired by Google Classroom, built with React, Vite, JavaScript, and plain CSS.

## Technology Stack

- React 18
- Vite 5
- JavaScript (ES modules)
- Plain CSS (`src/styles.css`)
- `react-icons` (Material-style icons)

## Running the Project

```bash
npm install
npm run dev
```

Build for production:

```bash
npm run build
```

## Supplied Image Assets

- **IITJ Dharohar Header Logo:**
  - Original supplied asset: `public/images/iitj-dharohar-logo.jpg`
  - Cropped header display copy (excess margins removed without altering the original asset): `public/images/iitj-dharohar-logo-cropped.jpg`
- **Gymkhana Concert Banner:**
  - Supplied asset: `public/images/gymkhana-concert.png`

### Replacing Images

1. Replace or add image files inside `public/images/`.
2. For the header logo, update the `src` attribute in [`src/components/Header.jsx`](src/components/Header.jsx) (or replace `public/images/iitj-dharohar-logo-cropped.jpg`).
3. For a class banner or logo, set `banner` or `logo` on the class entry in [`src/data/classes.js`](src/data/classes.js) (or via the **Edit** modal). Missing or broken images automatically fall back to the configured solid colour and first-letter initial.

## Adding & Editing Classes

- **Add a class:** Click the `+` button in the top-right header to open **Create a Class**, fill in the required class name and optional fields (section, owner, colour, logo path), and submit.
- **Edit class details:** Click the three-dot menu (`⋮`) on any class card and choose **Edit** to update its name, section, owner, colour, or logo path.
- **View class details:** Click any class card or its title to open the class details view.
- **Unenroll:** Choose **Unenroll** from a card's three-dot menu and confirm in the dialog.

## `localStorage` Persistence

Class changes (creations, edits, and removals) are persisted in browser `localStorage` under the key `iitj_dharohar_classes_v1` via `loadClasses()` and `saveClasses()` in [`src/data/classes.js`](src/data/classes.js).

- When no saved data exists, the app seeds the seven default classes (`Gymkhana`, `Ignus Dharohar`, `Prometeo Dharohar`, `TEDx Dharohar`, `RAID`, `DevlUp Labs`, and `SWC Dharohar`).
- Older saved data containing `"Admin Dharohar"` is automatically migrated to `"Gymkhana"` without duplicating entries.
