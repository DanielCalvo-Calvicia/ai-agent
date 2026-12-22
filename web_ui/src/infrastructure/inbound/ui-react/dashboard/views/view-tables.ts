import type { DataTableCell, DataTableColumn, DataTableRow } from '@/infrastructure/inbound/ui-react/shared/components/data-table/data-table';
import { dashboardMessages } from '../dashboard.messages';

// =============================================================================
// VIEW TABLES
// =============================================================================
// What each view of the service becomes on screen: tables of columns and rows, with the full content of a row in its
// detail so nothing is hidden. Only reading and formatting live here: no check of a value, no call, no router.

const columns = dashboardMessages.columns;

/** ViewTable is one table of a view: a title, its columns, its rows and, for a block of text, the text. */
export interface ViewTable {
  readonly id: string;
  readonly title: string;
  /** pack is the pack a table belongs to when the view is one view per pack (`models`, `mcp`, `prompts`, `schemas`); the panel groups the tables under its name. */
  readonly pack?: string;
  readonly columns: readonly DataTableColumn[];
  readonly rows: readonly DataTableRow[];
  /** text is shown above the rows when the table is a block of text (the generic prompt, for example). */
  readonly text?: string;
}

type Json = unknown;
type Obj = Readonly<Record<string, Json>>;

function obj(value: Json): Obj {
  return typeof value === 'object' && value !== null && !Array.isArray(value) ? (value as Obj) : {};
}

function list(value: Json): readonly Json[] {
  return Array.isArray(value) ? value : [];
}

function cell(value: Json): DataTableCell {
  if (value === null || value === undefined) return null;
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') return value;
  return JSON.stringify(value);
}

function names(value: Json): string {
  return list(value).map(String).join(', ');
}

function cost(value: Json): DataTableCell {
  return typeof value === 'number' ? value.toFixed(6) : null;
}

function short(value: Json): DataTableCell {
  return typeof value === 'string' ? value.slice(0, 12) : null;
}

function col(key: string, header: string): DataTableColumn {
  return { key, header };
}

/** TESTING_PATH is where the Testing page is; a session is opened there with `?session=`. */
export const TESTING_PATH = '/testing';

function sessions(content: Json): readonly ViewTable[] {
  const rows = list(content).map((entry): DataTableRow => {
    const item = obj(entry);
    const id = String(item.session_id ?? '');
    return {
      id,
      cells: {
        session: { href: `${TESTING_PATH}?session=${encodeURIComponent(id)}`, label: id },
        user: cell(item.user_name),
        name: cell(item.session_name),
        started: cell(item.started_at),
        messages: cell(item.messages),
        failed: cell(item.failed_messages),
        profiles: names(item.profiles),
        tokens: cell(item.total_tokens),
        cost: cost(item.cost_usd),
        waiting: item.waiting_for_an_answer === true ? String(item.waiting_profile ?? '✔') : null,
      },
      detail: item,
    };
  });
  return [
    {
      id: 'sessions',
      title: dashboardMessages.tables.sessions,
      columns: [col('session', columns.session), col('user', columns.user), col('name', columns.sessionName), col('started', columns.started), col('messages', columns.messages), col('failed', columns.failed), col('profiles', columns.profiles), col('tokens', columns.tokens), col('cost', columns.cost), col('waiting', columns.waiting)],
      rows,
    },
  ];
}

function profiles(content: Json): readonly ViewTable[] {
  const rows = list(content).map((entry): DataTableRow => {
    const item = obj(entry);
    return {
      id: String(item.name),
      cells: { name: cell(item.name), pack: cell(item.pack), enabled: item.enabled === true, flow: cell(item.flow), needsToken: item.needs_token === true, hash: short(item.profile_hash) },
      detail: item,
    };
  });
  return [{ id: 'profiles', title: dashboardMessages.tables.profiles, columns: [col('name', columns.name), col('pack', columns.pack), col('enabled', columns.enabled), col('flow', columns.flow), col('needsToken', columns.needsToken), col('hash', columns.hash)], rows }];
}

function flows(content: Json): readonly ViewTable[] {
  const rows = list(content).map((entry): DataTableRow => {
    const item = obj(entry);
    return { id: String(item.name), cells: { name: cell(item.name), pack: cell(item.pack), steps: names(item.steps) }, detail: item };
  });
  return [{ id: 'flows', title: dashboardMessages.tables.flows, columns: [col('name', columns.name), col('pack', columns.pack), col('steps', columns.steps)], rows }];
}

function steps(content: Json): readonly ViewTable[] {
  const rows = list(content).map((entry): DataTableRow => {
    const item = obj(entry);
    return {
      id: String(item.name),
      cells: { name: cell(item.name), pack: cell(item.pack), kind: cell(item.kind), reads: names(item.reads), writes: names(item.writes), promptFile: cell(item.prompt_file), schema: item.has_schema === true, usedBy: names(item.used_by_flows) },
      detail: item,
    };
  });
  return [{ id: 'steps', title: dashboardMessages.tables.steps, columns: [col('name', columns.name), col('pack', columns.pack), col('kind', columns.kind), col('reads', columns.reads), col('writes', columns.writes), col('promptFile', columns.promptFile), col('schema', columns.schema), col('usedBy', columns.usedBy)], rows }];
}

function models(content: Json): readonly ViewTable[] {
  const data = obj(content);
  const byStep: DataTableRow[] = [];
  for (const entry of list(data.profiles)) {
    const profile = obj(entry);
    for (const stepEntry of list(profile.steps)) {
      const item = obj(stepEntry);
      byStep.push({ id: `${String(profile.profile)}/${String(item.step)}`, cells: { profile: cell(profile.profile), step: cell(item.step), models: names(item.models), source: cell(item.source) }, detail: item });
    }
  }
  const sets = Object.entries(obj(data.model_sets)).map(([name, value]): DataTableRow => ({ id: name, cells: { modelSet: name, models: JSON.stringify(value) }, detail: value }));
  const prices = Object.entries(obj(data.prices)).map(([name, value]): DataTableRow => ({ id: name, cells: { model: name, inputPrice: cell(obj(value).input_per_million), outputPrice: cell(obj(value).output_per_million) }, detail: value }));
  const budget = [...Object.entries(obj(data.budget)), ...Object.entries(obj(data.retries))].map(([key, value]): DataTableRow => ({ id: key, cells: { key, value: cell(value) }, detail: typeof value === 'object' ? value : undefined }));
  return [
    { id: 'models-by-step', title: dashboardMessages.tables.modelsByStep, columns: [col('profile', columns.profile), col('step', columns.step), col('models', columns.models), col('source', columns.source)], rows: byStep },
    { id: 'model-sets', title: dashboardMessages.tables.modelSets, columns: [col('modelSet', columns.modelSet), col('models', columns.models)], rows: sets },
    { id: 'prices', title: dashboardMessages.tables.prices, columns: [col('model', columns.model), col('inputPrice', columns.inputPrice), col('outputPrice', columns.outputPrice)], rows: prices },
    { id: 'budget', title: dashboardMessages.tables.budget, columns: [col('key', columns.key), col('value', columns.value)], rows: budget },
  ];
}

function prompts(content: Json): readonly ViewTable[] {
  const data = obj(content);
  const texts: DataTableRow[] = [
    { id: 'generic', cells: { name: 'generic', text: cell(data.generic) }, detail: data.generic },
    { id: 'capabilities', cells: { name: 'capabilities', text: cell(data.capabilities) }, detail: data.capabilities },
  ].map((row) => ({ ...row, cells: { name: row.cells.name, text: typeof row.cells.text === 'string' ? `${row.cells.text.length} characters` : null } }));
  const stepRows = list(data.steps).map((entry): DataTableRow => {
    const item = obj(entry);
    return { id: String(item.step), cells: { step: cell(item.step), promptFile: cell(item.file) }, detail: item.text };
  });
  const changes = list(data.profile_changes).map((entry): DataTableRow => {
    const item = obj(entry);
    return { id: `${String(item.profile)}/${String(item.step)}`, cells: { profile: cell(item.profile), step: cell(item.step), replace: item.replace === null ? null : 'replaces', append: item.append === null ? null : 'appends' }, detail: item };
  });
  return [
    { id: 'prompt-texts', title: dashboardMessages.tables.promptTexts, columns: [col('name', columns.name), col('text', columns.text)], rows: texts },
    { id: 'prompt-steps', title: dashboardMessages.tables.prompts, columns: [col('step', columns.step), col('promptFile', columns.promptFile)], rows: stepRows },
    { id: 'prompt-changes', title: dashboardMessages.tables.profileChanges, columns: [col('profile', columns.profile), col('step', columns.step), col('replace', columns.replace), col('append', columns.append)], rows: changes },
  ];
}

function schemas(content: Json): readonly ViewTable[] {
  const rows = Object.entries(obj(content)).map(([name, value]): DataTableRow => ({ id: name, cells: { name, required: names(obj(value).required) }, detail: value }));
  return [{ id: 'schemas', title: dashboardMessages.tables.schemas, columns: [col('name', columns.name), col('required', columns.required)], rows }];
}

function mcp(content: Json): readonly ViewTable[] {
  const data = obj(content);
  const servers = list(data.servers).map((entry): DataTableRow => {
    const item = obj(entry);
    return { id: String(item.name), cells: { server: cell(item.name), transport: cell(item.transport), host: cell(item.host), tools: item.allowed_tools === null ? 'every tool the server lists' : names(item.allowed_tools), jobProtocol: cell(item.job_protocol) }, detail: item };
  });
  const scope = list(data.profiles).map((entry): DataTableRow => {
    const item = obj(entry);
    return { id: String(item.profile), cells: { profile: cell(item.profile), servers: Object.keys(obj(item.servers)).join(', ') }, detail: item };
  });
  return [
    { id: 'mcp-servers', title: dashboardMessages.tables.mcpServers, columns: [col('server', columns.server), col('transport', columns.transport), col('host', columns.host), col('tools', columns.tools), col('jobProtocol', columns.jobProtocol)], rows: servers },
    { id: 'mcp-scope', title: dashboardMessages.tables.mcpScope, columns: [col('profile', columns.profile), col('servers', columns.server)], rows: scope },
  ];
}

function configuration(content: Json): readonly ViewTable[] {
  const data = obj(content);
  const settings = obj(data.settings);
  const flat = Object.entries(data)
    .filter(([key]) => key !== 'settings' && key !== 'internal_groups')
    .map(([key, value]): DataTableRow => ({ id: key, cells: { key, value: typeof value === 'object' && value !== null ? names(value) || JSON.stringify(value) : cell(value) }, detail: typeof value === 'object' ? value : undefined }));
  const more = Object.entries(settings).map(([key, value]): DataTableRow => ({ id: `setting-${key}`, cells: { key, value: cell(value) } }));
  const groups = Object.entries(obj(data.internal_groups)).map(([key, value]): DataTableRow => ({ id: `group-${key}`, cells: { key, value: value === true } }));
  return [
    { id: 'configuration', title: dashboardMessages.tables.configuration, columns: [col('key', columns.key), col('value', columns.value)], rows: [...flat, ...more] },
    { id: 'internal-groups', title: dashboardMessages.tables.internalGroups, columns: [col('key', columns.key), col('value', columns.enabled)], rows: groups },
  ];
}

function usageRow(name: string, value: Json): DataTableRow {
  const item = obj(value);
  return { id: name, cells: { name, calls: cell(item.calls), promptTokens: cell(item.prompt_tokens), completionTokens: cell(item.completion_tokens), tokens: cell(item.total_tokens), cost: cost(item.cost_usd) }, detail: item };
}

function usage(content: Json): readonly ViewTable[] {
  const data = obj(content);
  const usageColumns = [col('name', columns.name), col('calls', columns.calls), col('promptTokens', columns.promptTokens), col('completionTokens', columns.completionTokens), col('tokens', columns.tokens), col('cost', columns.cost)];
  const group = (id: string, title: string, value: Json): ViewTable => ({ id, title, columns: usageColumns, rows: Object.entries(obj(value)).map(([name, entry]) => usageRow(name, entry)) });
  return [
    { id: 'usage-total', title: dashboardMessages.tables.usageTotal, columns: usageColumns, rows: data.total === undefined ? [] : [usageRow('total', data.total)] },
    group('usage-profile', dashboardMessages.tables.usageByProfile, data.by_profile),
    group('usage-flow', dashboardMessages.tables.usageByFlow, data.by_flow),
    group('usage-step', dashboardMessages.tables.usageByStep, data.by_step),
    group('usage-model', dashboardMessages.tables.usageByModel, data.by_model),
  ];
}

/**
 * perPack builds a view that the service answers once per pack (`{ by_pack: { <pack>: <the view of that pack> } }`, ADR-025) with the builder of the
 * flat view, on each pack's content: its tables are tagged with the pack and sorted by pack name. A flat content (a service with no packs) is built as it always was.
 */
function perPack(build: (content: Json) => readonly ViewTable[]): (content: Json) => readonly ViewTable[] {
  return (content: Json): readonly ViewTable[] => {
    const byPack = obj(content).by_pack;
    if (typeof byPack !== 'object' || byPack === null || Array.isArray(byPack)) return build(content);
    const tables: ViewTable[] = [];
    for (const [pack, packContent] of Object.entries(byPack as Obj).sort(([first], [second]) => first.localeCompare(second))) {
      for (const table of build(packContent)) tables.push({ ...table, id: `${pack}-${table.id}`, pack });
    }
    return tables;
  };
}

const BUILDERS: Readonly<Record<string, (content: Json) => readonly ViewTable[]>> = {
  sessions,
  profiles,
  flows,
  steps,
  models: perPack(models),
  prompts: perPack(prompts),
  schemas: perPack(schemas),
  mcp: perPack(mcp),
  configuration,
  usage,
};

/** PACK_FILTER_VIEWS are the views whose rows carry a `pack` and can be filtered by it. */
export const PACK_FILTER_VIEWS: readonly string[] = ['profiles', 'flows', 'steps'];

/** packsInView returns the packs found in the rows of a view that can be filtered (sorted, each once); anything else gives none. */
export function packsInView(view: string, content: unknown): readonly string[] {
  if (!PACK_FILTER_VIEWS.includes(view)) return [];
  const found = new Set<string>();
  for (const entry of list(content)) {
    const pack = obj(entry).pack;
    if (typeof pack === 'string' && pack.length > 0) found.add(pack);
  }
  return [...found].sort((first, second) => first.localeCompare(second));
}

/**
 * tablesOf turns the content of a view into its tables; `pack` keeps only the rows of that pack in the views that have a pack column (`profiles`, `flows`, `steps`). A view this page has no layout for, and a content that is not the shape
 * expected (every table empty, yet the content is not), still show: one row whose detail is the whole content, so nothing is hidden.
 */
export function tablesOf(view: string, content: unknown, pack?: string): readonly ViewTable[] {
  const build = BUILDERS[view];
  const built = build === undefined ? [] : build(content);
  const filtering = pack !== undefined && pack.length > 0 && PACK_FILTER_VIEWS.includes(view);
  const tables = filtering ? built.map((table) => ({ ...table, rows: table.rows.filter((row) => row.cells.pack === pack) })) : built;
  const empty = content === null || content === undefined || (Array.isArray(content) && content.length === 0) || (typeof content === 'object' && Object.keys(content as object).length === 0);
  if (tables.some((table) => table.rows.length > 0) || (tables.length > 0 && empty)) return tables;
  return [{ id: 'other', title: dashboardMessages.tables.other, columns: [col('name', columns.name)], rows: [{ id: 'content', cells: { name: view }, detail: content }] }];
}
