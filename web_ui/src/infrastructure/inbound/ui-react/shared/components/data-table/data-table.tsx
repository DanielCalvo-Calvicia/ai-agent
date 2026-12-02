import Link from 'next/link';
import { useState } from 'react';
import { tableMessages } from '@/infrastructure/inbound/ui-react/shared/messages/table.messages';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';

// =============================================================================
// DATA TABLE
// =============================================================================
// One table for every view: columns, rows, a pager only where there are more rows than one page,
// and, for each row that has one, its full detail. Nothing is hidden: what a cell shortens is in the detail.

/** DataTableCell is what a cell holds: text, a number, a flag, nothing, or a link. */
export type DataTableCell = string | number | boolean | null | { readonly href: string; readonly label: string };

/** DataTableColumn names a column and the key of its cell. */
export interface DataTableColumn {
  readonly key: string;
  readonly header: string;
}

/** DataTableRow is one row: its cells by column key and, optionally, its full detail. */
export interface DataTableRow {
  readonly id: string;
  readonly cells: Readonly<Record<string, DataTableCell>>;
  readonly detail?: unknown;
}

/** DEFAULT_PAGE_SIZE is how many rows a page shows. */
export const DEFAULT_PAGE_SIZE = 20;

function show(cell: DataTableCell | undefined) {
  if (cell === undefined || cell === null) return '';
  if (typeof cell === 'object') {
    return (
      <Link href={cell.href} className="underline">
        {cell.label}
      </Link>
    );
  }
  if (typeof cell === 'boolean') return cell ? '✔' : '✖';
  return String(cell);
}

/** DataTable renders the rows of one table. */
export function DataTable({ columns, rows, pageSize = DEFAULT_PAGE_SIZE, tableId }: Readonly<{ columns: readonly DataTableColumn[]; rows: readonly DataTableRow[]; pageSize?: number; tableId: string }>) {
  // The page belongs to the rows it was chosen for: other rows (a refresh, another view) start at the first page.
  const [chosen, setChosen] = useState<{ rows: readonly DataTableRow[]; page: number }>({ rows, page: 0 });
  const page = chosen.rows === rows ? chosen.page : 0;
  const setPage = (next: number) => setChosen({ rows, page: next });
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  const current = Math.min(page, pages - 1);
  const visible = rows.slice(current * pageSize, (current + 1) * pageSize);
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm" data-testid={`table-${tableId}`}>
          <thead>
            <tr className="border-b">
              {columns.map((column) => (
                <th key={column.key} scope="col" className="px-2 py-1 font-medium">
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => (
              <tr key={row.id} className="border-b align-top">
                {columns.map((column, index) => (
                  <td key={column.key} className="px-2 py-1">
                    {show(row.cells[column.key])}
                    {index === 0 && row.detail !== undefined ? (
                      <details className="mt-1">
                        <summary className="cursor-pointer text-xs text-muted-foreground">{tableMessages.detail}</summary>
                        <pre className="mt-1 max-h-96 overflow-auto rounded bg-muted p-2 text-xs">{typeof row.detail === 'string' ? row.detail : JSON.stringify(row.detail, null, 2)}</pre>
                      </details>
                    ) : null}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pages > 1 ? (
        <div className="mt-2 flex items-center gap-2 text-sm">
          <Button type="button" variant="outline" size="sm" disabled={current === 0} onClick={() => setPage(current - 1)}>
            {tableMessages.previous}
          </Button>
          <span>{tableMessages.page(current + 1, pages)}</span>
          <Button type="button" variant="outline" size="sm" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>
            {tableMessages.next}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
