// utils.js
// Utility functions used across the application.

// Import configuration constants.
import { LOCAL_STORAGE_KEY } from "./config.js";

/**
 * Creates a debounced version of the provided function.
 * The debounced function postpones its execution until after `wait`
 * milliseconds have elapsed since the last time it was invoked.
 *
 * @param {Function} func - The function to debounce.
 * @param {number} wait - The number of milliseconds to wait.
 * @returns {Function} A new debounced function.
 */
export function debounce(func, wait) {
  if (typeof func !== "function") {
    throw new TypeError("Expected a function for debounce");
  }
  if (typeof wait !== "number" || wait < 0) {
    throw new TypeError("Wait time must be a non‑negative number");
  }
  let timeoutId;
  return function debounced(...args) {
    const context = this;
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => {
      func.apply(context, args);
    }, wait);
  };
}

/**
 * Generates a reasonably unique string identifier.
 * Combines the current timestamp with a random suffix.
 *
 * @returns {string} A unique identifier.
 */
export function generateId() {
  const timestamp = Date.now().toString(36);
  const randomSuffix = Math.random().toString(36).substr(2, 5);
  return `${timestamp}-${randomSuffix}`;
}

/**
 * Saves an array of notes to `localStorage` under the configured key.
 *
 * @param {Array<any>} notesArray - The notes to persist.
 */
export function saveNotes(notesArray) {
  try {
    const serialized = JSON.stringify(notesArray);
    localStorage.setItem(LOCAL_STORAGE_KEY, serialized);
  } catch (error) {
    console.error("Failed to save notes to localStorage:", error);
  }
}

/**
 * Loads notes from `localStorage`.
 * Returns an empty array if no data is present or parsing fails.
 *
 * @returns {Array<any>} The retrieved notes.
 */
export function loadNotes() {
  try {
    const serialized = localStorage.getItem(LOCAL_STORAGE_KEY);
    if (!serialized) {
      return [];
    }
    const parsed = JSON.parse(serialized);
    return Array.isArray(parsed) ? parsed : [];
  } catch (error) {
    console.error("Failed to load notes from localStorage:", error);
    return [];
  }
}
