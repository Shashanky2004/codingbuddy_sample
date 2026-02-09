// Configuration module for application-wide constants and DOM selectors

// Local storage key for persisting notes
export const LOCAL_STORAGE_KEY = 'note-taker-notes';

// DOM element IDs used throughout the app
export const NOTE_FORM_ID = 'note-form';
export const NOTE_LIST_ID = 'note-list';
export const SEARCH_INPUT_ID = 'search-input';
export const CLEAR_ALL_BTN_ID = 'clear-all-btn';

/**
 * Helper to retrieve a DOM element by its ID.
 *
 * @param {string} id - The ID of the element to retrieve.
 * @returns {HTMLElement | null} The DOM element with the given ID, or null if not found.
 */
export function getElement(id) {
  return document.getElementById(id);
}
