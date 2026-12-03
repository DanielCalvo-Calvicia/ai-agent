import { useMemo } from 'react';
import { CollapsibleSection } from '@/infrastructure/inbound/ui-react/shared/components/data-table/collapsible-section';
import { DataTable } from '@/infrastructure/inbound/ui-react/shared/components/data-table/data-table';
import { EmptyState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { dashboardMessages } from '../dashboard.messages';
import { tablesOf } from '../views/view-tables';

/** ViewPanel shows the tables of one view, each one collapsible with its row count; a table with no rows says so. */
export function ViewPanel({ view, content }: Readonly<{ view: string; content: unknown }>) {
  // The same content gives the same rows, so a table keeps its page until the content changes.
  const tables = useMemo(() => tablesOf(view, content), [view, content]);
  return (
    <div className="space-y-3" data-testid={`view-${view}`}>
      {tables.map((table) => (
        <CollapsibleSection key={table.id} title={table.title} summary={dashboardMessages.rows(table.rows.length)}>
          {table.rows.length === 0 ? <EmptyState text={dashboardMessages.empty} /> : <DataTable tableId={table.id} columns={table.columns} rows={table.rows} />}
        </CollapsibleSection>
      ))}
    </div>
  );
}
