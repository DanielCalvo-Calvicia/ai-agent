// #############################################################################
// TRACE RULES
// #############################################################################

// =============================================================================
// TraceId
// =============================================================================
/** TRACE_ID_MAX_LENGTH is the longest id of a message, in characters. */
export const TRACE_ID_MAX_LENGTH = 128;

/** TRACE_ID_PATTERN is what an id may contain: letters, digits, `.`, `_` and `-`. */
export const TRACE_ID_PATTERN = /^[A-Za-z0-9._-]+$/;

// =============================================================================
// NodePath
// =============================================================================
/** NODE_SEPARATOR separates the segments of a node path: `<step>/<attempt>/model/<n>`. */
export const NODE_SEPARATOR = '/';

/** CALL_KINDS maps the third segment of a node path to the kind of call it is. */
export const CALL_KINDS: Readonly<Record<string, 'model_call' | 'tool_call'>> = { model: 'model_call', tool: 'tool_call' };

// =============================================================================
// TraceEvent
// =============================================================================
/** EVENT_TYPES is the closed list of the types of event the service writes (PR-007 section 2.5). */
export const EVENT_TYPES = [
  'message_accepted',
  'step_started',
  'step_skipped',
  'prompt_built',
  'model_call_started',
  'model_call_ended',
  'model_retry',
  'model_fallback',
  'tool_call_started',
  'tool_call_ended',
  'step_attempt',
  'step_state_written',
  'step_ended',
  'flow_stopped',
  'response_built',
  'message_ended',
  'trace_truncated',
] as const;

/** TraceEventType is one of EVENT_TYPES. */
export type TraceEventType = (typeof EVENT_TYPES)[number];

// =============================================================================
// TraceNode
// =============================================================================
/** TraceNodeKind says what a node of the tree is: a step of the flow, a call to a model or a call to a tool. */
export type TraceNodeKind = 'step' | 'model_call' | 'tool_call';

/** TraceNodeStatus says where a node is: `pending` (not reached), `running`, `ended`, `failed`, `skipped` (not run: the flow stopped before it) or `stopped` (the flow stopped here to ask or to refuse). */
export type TraceNodeStatus = 'pending' | 'running' | 'ended' | 'failed' | 'skipped' | 'stopped';
