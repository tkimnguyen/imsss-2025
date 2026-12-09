import { useEffect, useLayoutEffect, useState } from 'react';

// useLayoutEffect, so a page opened by following a link inside the site
// doesn't paint the first value; the server only has useEffect.
const useBrowserEffect =
  typeof window === 'undefined' ? useEffect : useLayoutEffect;

/**
 * False on the server and in the browser's first render, then true.
 *
 * Dates are formatted in the site's time zone until this is true, so the
 * browser's first render matches the server's HTML, then in the visitor's
 * own time zone.
 */
const useInBrowser = () => {
  const [inBrowser, setInBrowser] = useState(false);
  useBrowserEffect(() => setInBrowser(true), []);
  return inBrowser;
};

export default useInBrowser;
