// #############################################################################
// TESTING RULES
// #############################################################################

// =============================================================================
// SessionId and PauseId
// =============================================================================
/** ID_MAX_LENGTH is the longest session id or pause id, in characters. */
export const ID_MAX_LENGTH = 128;

/** ID_PATTERN is what a session id or a pause id may contain: letters, digits, `.`, `_`, `:` and `-`. */
export const ID_PATTERN = /^[A-Za-z0-9._:-]+$/;

// =============================================================================
// ProfileName
// =============================================================================
/** PROFILE_NAME_MAX_LENGTH is the longest profile name, in characters. */
export const PROFILE_NAME_MAX_LENGTH = 64;

/** PROFILE_NAME_PATTERN is what the service accepts as a profile name (it starts with a lower-case letter or a digit; `-` allowed since T-13.7). */
export const PROFILE_NAME_PATTERN = /^[a-z0-9][a-z0-9_-]*$/;

// =============================================================================
// MessageText
// =============================================================================
/** MESSAGE_MAX_LENGTH is the longest text the page sends as one message, in characters. */
export const MESSAGE_MAX_LENGTH = 10000;
