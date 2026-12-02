// #############################################################################
// DASHBOARD RULES
// #############################################################################

// =============================================================================
// ViewName
// =============================================================================
/** VIEW_NAMES is the closed list of the read-only views of the service (`/internal/dashboard/<view>`). */
export const VIEW_NAMES = ['sessions', 'profiles', 'flows', 'steps', 'models', 'prompts', 'schemas', 'mcp', 'configuration', 'usage'] as const;

/** ViewNameValue is one of VIEW_NAMES. */
export type ViewNameValue = (typeof VIEW_NAMES)[number];

/** VIEWS_WITH_ENTRIES are the views that also answer for one entry by name (`/internal/dashboard/<view>/<name>`). */
export const VIEWS_WITH_ENTRIES: readonly ViewNameValue[] = ['profiles', 'flows', 'steps'];

// =============================================================================
// PromptSelection
// =============================================================================
/** SELECTION_NAME_PATTERN is what a profile or step name may contain in the prompt preview: lower-case letters, digits, `_` and `-`. */
export const SELECTION_NAME_PATTERN = /^[a-z0-9][a-z0-9_-]*$/;

/** SELECTION_NAME_MAX_LENGTH is the longest profile or step name, in characters. */
export const SELECTION_NAME_MAX_LENGTH = 64;
