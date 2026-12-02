// =============================================================================
// DEFINITION FIELDS
// =============================================================================
// Which fields the form of each kind offers, and where in the stored content each one lives. Only the shape of the
// content is known here; whether a value is right is decided by the service when it checks the new definition.

import { definitionsMessages } from './definitions.messages';

/** FieldKind is how a field is edited. */
export type FieldKind = 'text' | 'textarea' | 'list' | 'select' | 'steps' | 'modelmap';

/** FieldSpec is one field of a form: where it lives in the content, its label and how it is edited. A path segment `*` is the only key of the object (an MCP server file is keyed by its name). */
export interface FieldSpec {
  readonly id: string;
  readonly label: string;
  readonly kind: FieldKind;
  readonly path: readonly string[];
  readonly options?: readonly string[];
}

const labels = definitionsMessages.fields;

/** FIELDS_BY_KIND is the form of each kind that can have a tagged copy. */
export const FIELDS_BY_KIND: Readonly<Record<string, readonly FieldSpec[]>> = {
  profile: [
    { id: 'about', label: labels.about, kind: 'textarea', path: ['about'] },
    { id: 'flow', label: labels.flow, kind: 'text', path: ['flow'] },
    { id: 'models', label: labels.models, kind: 'text', path: ['models'] },
    { id: 'servers', label: labels.servers, kind: 'list', path: ['tools', 'servers'] },
    { id: 'requires', label: labels.requires, kind: 'list', path: ['inputs', 'requires'] },
    { id: 'accepts', label: labels.accepts, kind: 'list', path: ['inputs', 'accepts'] },
    { id: 'default_return', label: labels.defaultReturn, kind: 'select', path: ['default_return'], options: ['', 'text', 'full'] },
    { id: 'tested', label: labels.tested, kind: 'text', path: ['tested'] },
  ],
  flow: [
    { id: 'about', label: labels.about, kind: 'textarea', path: ['about'] },
    { id: 'steps', label: labels.steps, kind: 'steps', path: ['steps'] },
    { id: 'result_from', label: labels.resultFrom, kind: 'text', path: ['result_from'] },
    { id: 'on_pause', label: labels.onPause, kind: 'text', path: ['on_pause'] },
    { id: 'on_resume', label: labels.onResume, kind: 'text', path: ['on_resume'] },
  ],
  step: [
    { id: 'about', label: labels.about, kind: 'textarea', path: ['about'] },
    { id: 'kind', label: labels.kind, kind: 'select', path: ['kind'], options: ['llm', 'llm_per_action', 'code'] },
    { id: 'prompt_file', label: labels.promptFile, kind: 'text', path: ['prompt', 'file'] },
    { id: 'default_models', label: labels.defaultModels, kind: 'list', path: ['default_models'] },
    { id: 'group', label: labels.group, kind: 'text', path: ['group'] },
  ],
  model_set: [
    { id: '_about', label: labels.about, kind: 'textarea', path: ['_about'] },
    { id: 'models', label: labels.modelMap, kind: 'modelmap', path: [] },
  ],
  mcp_server: [
    { id: 'transport', label: labels.transport, kind: 'select', path: ['*', 'type'], options: ['streamable_http', 'sse'] },
    { id: 'url', label: labels.url, kind: 'text', path: ['*', 'url'] },
    { id: 'job_protocol', label: labels.jobProtocol, kind: 'text', path: ['*', 'job_protocol'] },
    { id: 'allowed_tools', label: labels.allowedTools, kind: 'list', path: ['*', 'allowed_tools'] },
  ],
  prompt: [{ id: 'text', label: labels.text, kind: 'textarea', path: [] }],
};

type Json = unknown;
type Obj = Readonly<Record<string, Json>>;

function isObject(value: Json): value is Obj {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function resolve(content: Json, segment: string): string {
  if (segment !== '*') return segment;
  return isObject(content) ? (Object.keys(content)[0] ?? segment) : segment;
}

/** getAt reads the value at a path of the content; undefined when it is not there. */
export function getAt(content: Json, path: readonly string[]): Json {
  let current = content;
  for (const segment of path) {
    if (!isObject(current)) return undefined;
    current = current[resolve(current, segment)];
  }
  return current;
}

/** setAt returns a copy of the content with the value at the path replaced; `undefined` removes the key. The content it was given is not changed. */
export function setAt(content: Json, path: readonly string[], value: Json): Json {
  if (path.length === 0) return value;
  const base: Obj = isObject(content) ? content : {};
  const [head, ...rest] = path;
  const key = resolve(base, head);
  if (rest.length === 0 && value === undefined) {
    const { [key]: _removed, ...kept } = base;
    void _removed;
    return kept;
  }
  return { ...base, [key]: setAt(base[key], rest, value) };
}

/** listOf turns the text a user typed (one entry per line or separated by commas) into a list of names; a blank text is no list. */
export function listOf(text: string): readonly string[] | undefined {
  const entries = text.split(/[\n,]/).map((entry) => entry.trim()).filter((entry) => entry.length > 0);
  return entries.length === 0 ? undefined : entries;
}

/** MODEL_SET_META are the keys of a model set file that are not a row of models. */
export const MODEL_SET_META: readonly string[] = ['schema_version', 'name', '_about'];
