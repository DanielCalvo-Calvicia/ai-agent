import type { JsonObject, JsonValue } from '../../base/json-value';

// =============================================================================
// REWRITE REFERENCES
// =============================================================================

// A tagged copy of a definition must point at the tagged copies made in the same chain. The references are
// found by the keys the service's files use: a profile has `flow`, `models` (a model set), `tools.servers`, and
// `overrides` and `flows` keyed by step and flow; a flow has `steps[].step` and `result_from`; a step has
// `prompt.file`; an override has `prompt_append.file` or `prompt_replace.file`. A value is replaced only when
// the exact name was renamed in this chain, so nothing else is touched.

/** Renames maps `<kind>/<old name>` to the new name of every definition copied in one chain. */
export type Renames = ReadonlyMap<string, string>;

function renamed(kind: string, value: string, renames: Renames): string {
  return renames.get(`${kind}/${value}`) ?? value;
}

function isObject(value: JsonValue): value is JsonObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function rewriteValue(value: JsonValue, renames: Renames): JsonValue {
  if (Array.isArray(value)) return value.map((entry) => rewriteValue(entry, renames));
  if (isObject(value)) return rewriteObject(value, renames);
  return value;
}

function rewriteKeys(entries: JsonObject, kind: string, renames: Renames): JsonObject {
  const out: Record<string, JsonValue> = {};
  for (const [key, value] of Object.entries(entries)) out[renamed(kind, key, renames)] = rewriteValue(value, renames);
  return out;
}

function rewriteObject(source: JsonObject, renames: Renames): JsonObject {
  const out: Record<string, JsonValue> = {};
  for (const [key, value] of Object.entries(source)) {
    if (key === 'flow' && typeof value === 'string') out[key] = renamed('flow', value, renames);
    else if (key === 'models' && typeof value === 'string') out[key] = renamed('model_set', value, renames);
    else if (key === 'step' && typeof value === 'string') out[key] = renamed('step', value, renames);
    else if (key === 'result_from' && typeof value === 'string') out[key] = renamed('step', value, renames);
    else if (key === 'file' && typeof value === 'string') out[key] = renamed('prompt', value, renames);
    else if (key === 'servers' && Array.isArray(value)) out[key] = value.map((entry) => (typeof entry === 'string' ? renamed('mcp_server', entry, renames) : entry));
    else if (key === 'overrides' && isObject(value)) out[key] = rewriteKeys(value, 'step', renames);
    else if (key === 'flows' && isObject(value)) out[key] = rewriteKeys(value, 'flow', renames);
    else out[key] = rewriteValue(value, renames);
  }
  return out;
}

/**
 * rewriteReferences returns the content of the new version of a definition: its `name` is the new name and every
 * reference to a definition renamed in the same chain points at the new name. A prompt (plain text) is returned as it is.
 */
export function rewriteReferences(kind: string, content: JsonValue, newName: string, renames: Renames): JsonValue {
  if (kind === 'prompt' || !isObject(content)) return content;
  if (kind === 'mcp_server') {
    // the file of an MCP server is `{ "<name>": { ... } }`: the copy is keyed by its new name and has no `name` field
    const [only] = Object.values(content);
    return { [newName]: only === undefined ? {} : rewriteValue(only, renames) };
  }
  return { ...rewriteObject(content, renames), name: newName };
}
