// script.js
// Data model and persistence layer for the note-taking application.

// Import required utilities and configuration constants.
import { LOCAL_STORAGE_KEY, getElement, NOTE_LIST_ID, SEARCH_INPUT_ID } from "./config.js";
import { saveNotes, loadNotes, generateId, debounce } from "./utils.js";

/**
 * Represents a single note.
 */
export class Note {
  /**
   * @param {string} id - Unique identifier for the note.
   * @param {string} title - Title of the note.
   * @param {string} content - Body/content of the note.
   * @param {string} createdAt - ISO string representing the creation date.
   */
  constructor(id, title, content, createdAt) {
    this.id = id;
    this.title = title;
    this.content = content;
    this.createdAt = createdAt;
  }
}

/**
 * In‑memory collection of notes. Initialized from localStorage.
 * @type {Array<Note>}
 */
let notes = loadNotes();

/**
 * Adds a new note to the collection and persists it.
 *
 * @param {string} title - Title of the new note.
 * @param {string} content - Content of the new note.
 * @returns {Array<Note>} Updated array of notes.
 */
export function addNote(title, content) {
  try {
    const id = generateId();
    const createdAt = new Date().toISOString();
    const newNote = new Note(id, title, content, createdAt);
    notes.push(newNote);
    saveNotes(notes);
    return notes;
  } catch (error) {
    console.error("Failed to add note:", error);
    return notes;
  }
}

/**
 * Updates an existing note identified by `id`.
 *
 * @param {string} id - Identifier of the note to update.
 * @param {string} newTitle - New title for the note.
 * @param {string} newContent - New content for the note.
 * @returns {Array<Note>} Updated array of notes.
 */
export function updateNote(id, newTitle, newContent) {
  try {
    const note = notes.find((n) => n.id === id);
    if (!note) {
      console.warn(`Note with id "${id}" not found.`);
      return notes;
    }
    note.title = newTitle;
    note.content = newContent;
    // Optionally, you could update a modified timestamp here.
    saveNotes(notes);
    return notes;
  } catch (error) {
    console.error("Failed to update note:", error);
    return notes;
  }
}

/**
 * Deletes a note from the collection.
 *
 * @param {string} id - Identifier of the note to delete.
 * @returns {Array<Note>} Updated array of notes.
 */
export function deleteNote(id) {
  try {
    notes = notes.filter((n) => n.id !== id);
    saveNotes(notes);
    return notes;
  } catch (error) {
    console.error("Failed to delete note:", error);
    return notes;
  }
}

/**
 * Removes all notes from storage and resets the in‑memory array.
 *
 * @returns {Array<Note>} Empty array.
 */
export function clearAllNotes() {
  try {
    notes = [];
    saveNotes(notes);
    return notes;
  } catch (error) {
    console.error("Failed to clear all notes:", error);
    return notes;
  }
}

// Export the current notes array for read‑only access if needed.
export function getAllNotes() {
  return notes;
}

/** ------------------------------------------------------------------
 * UI Rendering Utilities
 * ------------------------------------------------------------------ */

/**
 * Create a DOM element representing a single note card.
 *
 * @param {Note} note - The note object to render.
 * @returns {HTMLElement} The constructed note card element.
 */
export function renderNoteCard(note) {
  try {
    // Card container
    const card = document.createElement("div");
    card.className = "note-card";
    card.dataset.id = note.id;

    // Title
    const titleEl = document.createElement("h3");
    titleEl.className = "note-title";
    titleEl.textContent = note.title;
    card.appendChild(titleEl);

    // Content
    const contentEl = document.createElement("p");
    contentEl.className = "note-content";
    contentEl.textContent = note.content;
    card.appendChild(contentEl);

    // Button container
    const btnContainer = document.createElement("div");
    btnContainer.className = "note-actions";

    // Edit button
    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.className = "note-edit-btn";
    editBtn.dataset.id = note.id;
    editBtn.setAttribute("aria-label", `Edit note ${note.title}`);
    editBtn.textContent = "Edit";
    btnContainer.appendChild(editBtn);

    // Delete button
    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "note-delete-btn";
    deleteBtn.dataset.id = note.id;
    deleteBtn.setAttribute("aria-label", `Delete note ${note.title}`);
    deleteBtn.textContent = "Delete";
    btnContainer.appendChild(deleteBtn);

    card.appendChild(btnContainer);
    return card;
  } catch (error) {
    console.error("Error rendering note card:", error);
    return document.createElement("div"); // fallback empty element
  }
}

/**
 * Render a list of notes into the designated container.
 * If no argument is provided, the full in‑memory `notes` array is used.
 *
 * @param {Array<Note>} [noteArray=notes] - The notes to render.
 */
export function renderNoteList(noteArray = notes) {
  try {
    const container = getElement(NOTE_LIST_ID);
    if (!container) {
      console.warn(`Container with ID "${NOTE_LIST_ID}" not found.`);
      return;
    }
    // Clear previous content
    container.innerHTML = "";
    // Append each note card
    noteArray.forEach((note) => {
      const card = renderNoteCard(note);
      container.appendChild(card);
    });
  } catch (error) {
    console.error("Failed to render note list:", error);
  }
}

/**
 * Show a temporary feedback/toast message to the user.
 *
 * @param {string} message - Text to display.
 * @param {string} [type='info'] - Visual style identifier (e.g., 'info', 'error', 'success').
 */
export function showFeedback(message, type = "info") {
  try {
    const toast = document.createElement("div");
    toast.className = `feedback-toast feedback-${type}`;
    toast.textContent = message;
    // Simple styling hook – ensure the CSS for .feedback-toast exists in the project.
    document.body.appendChild(toast);
    // Auto‑remove after 3 seconds
    setTimeout(() => {
      toast.remove();
    }, 3000);
  } catch (error) {
    console.error("Failed to show feedback:", error);
  }
}

/** ------------------------------------------------------------------
 * Search / Filtering Logic
 * ------------------------------------------------------------------ */

/**
 * Returns a subset of notes whose title or content includes the query string.
 * Matching is case‑insensitive.
 *
 * @param {string} query - The search term entered by the user.
 * @returns {Array<Note>} Filtered notes.
 */
export function filterNotes(query) {
  try {
    const lower = query.trim().toLowerCase();
    if (!lower) return notes;
    return notes.filter(
      (note) =>
        note.title.toLowerCase().includes(lower) ||
        note.content.toLowerCase().includes(lower)
    );
  } catch (error) {
    console.error("Error filtering notes:", error);
    return notes;
  }
}

// Attach a debounced input listener for live search filtering.
(function initSearch() {
  const searchInput = getElement(SEARCH_INPUT_ID);
  if (!searchInput) {
    console.warn(`Search input with ID "${SEARCH_INPUT_ID}" not found.`);
    return;
  }

  const handleInput = debounce((event) => {
    const { value } = event.target;
    const trimmed = value.trim();
    if (trimmed === "") {
      renderNoteList(); // render full list
    } else {
      const filtered = filterNotes(trimmed);
      renderNoteList(filtered);
    }
  }, 300);

  searchInput.addEventListener("input", handleInput);
})();
