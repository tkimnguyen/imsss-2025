/** The Plone user guide, and whether a user has closed the banner about it. */
export const USER_GUIDE_URL =
  'https://training.plone.org/content-editing/index.html';

/** Remembered per user, in this browser only. */
export const storageKey = (userId) =>
  `imsss-user-guide-banner-closed:${userId}`;

export const wasClosed = (userId, storage) => {
  try {
    return Boolean(storage?.getItem(storageKey(userId)));
  } catch {
    return false;
  }
};

export const markClosed = (userId, storage) => {
  try {
    storage?.setItem(storageKey(userId), new Date().toISOString());
  } catch {
    // Private browsing: it stays closed until the next page load.
  }
};
