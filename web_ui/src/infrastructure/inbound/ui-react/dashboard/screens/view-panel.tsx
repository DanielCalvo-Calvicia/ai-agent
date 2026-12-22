import { useMemo, useState } from 'react';
import { CollapsibleSection } from '@/infrastructure/inbound/ui-react/shared/components/data-table/collapsible-section';
import { DataTable } from '@/infrastructure/inbound/ui-react/shared/components/data-table/data-table';
import { EmptyState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { dashboardMessages } from '../dashboard.messages';
import { packsInView, tablesOf, type ViewTable } from '../views/view-tables';

/** ALL_PACKS is the value of the pack filter that shows every pack. */
const ALL_PACKS = '';

/** groupByPack keeps the tables in order and puts the ones of one pack together under its name; a table of no pack stands alone. */
function groupByPack(tables: readonly ViewTable[]): readonly { readonly pack: string | undefined; readonly tables: readonly ViewTable[] }[] {
  const groups: { pack: string | undefined; tables: ViewTable[] }[] = [];
  for (const table of tables) {
    const last = groups[groups.length - 1];
    if (last !== undefined && last.pack === table.pack) last.tables.push(table);
    else groups.push({ pack: table.pack, tables: [table] });
  }
  return groups;
}

/**
 * ViewPanel shows the tables of one view, each one collapsible with its row count; a table with no rows says so. A view that is one per pack
 * (`models`, `mcp`, `prompts`, `schemas`) shows a group of tables under the name of each pack; `profiles`, `flows` and `steps` have a pack column and a pack filter.
 */
export function ViewPanel({ view, content }: Readonly<{ view: string; content: unknown }>) {
  const [pack, setPack] = useState<string>(ALL_PACKS);
  const packs = useMemo(() => packsInView(view, content), [view, content]);
  // A pack that is no longer in the content (another view, a reload) is not a filter any more.
  const filter = packs.includes(pack) ? pack : ALL_PACKS;
  // The same content gives the same rows, so a table keeps its page until the content or the filter changes.
  const tables = useMemo(() => tablesOf(view, content, filter), [view, content, filter]);
  const groups = useMemo(() => groupByPack(tables), [tables]);
  return (
    <div className="space-y-3" data-testid={`view-${view}`}>
      {packs.length === 0 ? null : (
        <label className="flex items-center gap-2 text-sm">
          {dashboardMessages.packFilter.label}
          <select aria-label={dashboardMessages.packFilter.label} className="rounded border bg-background px-2 py-1 text-sm" value={filter} onChange={(event) => setPack(event.target.value)}>
            <option value={ALL_PACKS}>{dashboardMessages.packFilter.all}</option>
            {packs.map((entry) => (
              <option key={entry} value={entry}>
                {entry}
              </option>
            ))}
          </select>
        </label>
      )}
      {groups.map((group) => (
        <section key={group.pack ?? 'view'} className="space-y-3" aria-label={group.pack === undefined ? undefined : dashboardMessages.packGroup(group.pack)} data-testid={group.pack === undefined ? undefined : `pack-${group.pack}`}>
          {group.pack === undefined ? null : <h3 className="font-medium">{dashboardMessages.packGroup(group.pack)}</h3>}
          {group.tables.map((table) => (
            <CollapsibleSection key={table.id} title={table.title} summary={dashboardMessages.rows(table.rows.length)}>
              {table.rows.length === 0 ? <EmptyState text={dashboardMessages.empty} /> : <DataTable tableId={table.id} columns={table.columns} rows={table.rows} />}
            </CollapsibleSection>
          ))}
        </section>
      ))}
    </div>
  );
}
