import { createBrowserContainer, type BrowserControllers } from '../containers/browser-container';

// =============================================================================
// BROWSER CONTROLLERS
// =============================================================================

let shared: BrowserControllers | undefined;

/**
 * browserControllers returns the controllers of the page, built the first time and kept for the life of the tab, so the
 * Dashboard and Testing menus share one session and one live stream while the user moves between them.
 */
export function browserControllers(): BrowserControllers {
  shared ??= createBrowserContainer();
  return shared;
}
