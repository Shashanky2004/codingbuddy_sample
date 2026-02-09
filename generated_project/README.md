# Note Taker

A lightweight, client‑side note‑taking web application built with **plain JavaScript (ES modules)**, **HTML5**, and **CSS3**.  All data is persisted in the browser's `localStorage`, so the app works offline and requires no server.

---

## Table of Contents
- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Setup & Running](#setup--running)
- [File Structure & Module Interaction](#file-structure--module-interaction)
- [Usage Guide](#usage-guide)
- [Design Decisions](#design-decisions)
- [Potential Extensions](#potential-extensions)
- [License](#license)

---

## Overview

`Note Taker` lets users create, edit, delete, search, and clear notes directly in the browser.  The UI is responsive, accessible, and provides instant feedback via toast messages.  Because the app is entirely static, you can open `index.html` in any modern browser and start taking notes immediately.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Markup** | HTML5 (semantic elements) |
| **Styling** | CSS3 with custom properties (design tokens) |
| **Logic** | JavaScript (ES 2023) using ES modules (`type="module"`) |
| **Persistence** | `localStorage` (browser built‑in) |
| **Build / Tooling** | None – pure static files; can be served by any static HTTP server |

---

## Features

- **Create notes** with a title and multi‑line content.
- **Edit** and **delete** individual notes.
- **Live search** with debounce (300 ms) for fast filtering.
- **Clear all** notes with a single button.
- **Persist notes** across page reloads using `localStorage`.
- **Responsive layout** – two‑column view on desktop, single column on mobile.
- **Accessible** – proper ARIA roles, focus outlines, and keyboard‑friendly controls.
- **Toast feedback** for actions (add, update, delete, error handling).

---

## Setup & Running

1. **Clone the repository** (or download the zip):
   ```bash
   git clone https://github.com/your‑username/note‑taker.git
   cd note-taker
   ```
2. **Open the application**:
   - Simply double‑click `index.html` or open it in a browser via `file://` URL.
   - *Optional*: Serve the folder with a static server (e.g., `python -m http.server 8000`) to avoid any CSP restrictions on some browsers.
3. The app loads automatically – no build step or npm install required.

---

## File Structure & Module Interaction

```
project-root/
│
├─ index.html          # Entry point – loads CSS and JS modules
├─ styles.css          # All visual styling, design tokens, responsive grid
├─ config.js           # Centralised constants & helper to fetch DOM elements
├─ utils.js            # Re‑usable utilities (debounce, ID generation, storage)
└─ script.js           # Core data model, business logic, and UI rendering
```

### How the modules work together
1. **`config.js`** – Exposes constants such as DOM element IDs and the `localStorage` key. It also provides a tiny helper `getElement(id)` used throughout the app.
2. **`utils.js`** – Implements generic helpers:
   - `debounce(fn, wait)`: used for the live‑search input to reduce unnecessary renders.
   - `generateId()`: creates a unique identifier for each note.
   - `saveNotes()` / `loadNotes()`: abstract the `localStorage` interactions.
3. **`script.js`** – The heart of the application:
   - Defines the `Note` class and in‑memory `notes` array (initialised from `loadNotes`).
   - Provides CRUD functions (`addNote`, `updateNote`, `deleteNote`, `clearAllNotes`).
   - Contains UI rendering helpers (`renderNoteCard`, `renderNoteList`) that build DOM elements using the IDs from `config.js`.
   - Sets up the debounced search listener (importing `debounce` from `utils.js`).
4. **`index.html`** – Imports the modules as ES modules (`type="module"`). The script tags are deferred so the DOM is ready when the modules execute.
5. **`styles.css`** – Uses CSS custom properties defined in `:root` for colours, spacing, and typography. The layout switches from a single‑column to a two‑column grid at `min-width: 768px`.

---

## Usage Guide

1. **Add a Note**
   - Fill in *Title* and *Content* fields.
   - Click **Add Note**. The note appears in the list and is saved to `localStorage`.
2. **Edit a Note**
   - Click the **Edit** button on a note card. (Implementation of the edit UI is left as an exercise – the function `updateNote` is ready to be called.)
3. **Delete a Note**
   - Click the **Delete** button on a note card. The note disappears and storage updates.
4. **Search**
   - Type into the **Search notes…** input. Results filter in real‑time after a 300 ms debounce.
5. **Clear All**
   - Press the **Clear All Notes** button to wipe the entire collection.

> **Note**: The application shows temporary toast messages (e.g., "Note added", "Error saving") at the bottom‑right corner.

### Screenshots (optional)
> Include screenshots here if you wish, e.g.:
>
> ![Note list view](docs/screenshots/list-view.png)
>
> ![Add note form](docs/screenshots/add-form.png)

---

## Design Decisions

- **`localStorage`** – Chosen for its simplicity and zero‑dependency nature. It provides instant persistence without a backend and works offline.
- **Debounce implementation** – A custom `debounce` function lives in `utils.js` to avoid pulling in a heavy library (like Lodash) for a single use‑case. The 300 ms delay balances responsiveness with performance.
- **Modular architecture** – Separating constants (`config.js`), generic helpers (`utils.js`), and business logic/UI (`script.js`) keeps the codebase maintainable and testable.
- **ES modules** – Modern browsers support native modules, eliminating the need for bundlers or transpilers.
- **Accessibility** – Focus outlines, ARIA live region (`#feedback`), and semantic HTML ensure the app is usable with keyboard navigation and screen readers.

---

## Potential Extensions

- **Edit UI** – Add a modal or inline editing form that calls `updateNote`.
- **Tagging / Categories** – Extend the `Note` model with a `tags` array and filter UI.
- **Export / Import** – Provide JSON export/import to move notes between browsers.
- **Sync** – Integrate with a cloud storage API (e.g., Firebase) for cross‑device sync.
- **Unit Tests** – Add Jest tests for utilities and CRUD functions.
- **Progressive Web App (PWA)** – Add a service worker and manifest to make the app installable.

---

## License

This project is licensed under the MIT License – see the `LICENSE` file for details.
