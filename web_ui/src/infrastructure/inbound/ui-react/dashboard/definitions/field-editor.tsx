import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { definitionsMessages } from './definitions.messages';
import { getAt, listOf, MODEL_SET_META, setAt, type FieldSpec } from './definition-fields';

const box = 'mt-1 block w-full rounded border bg-background px-2 py-1 text-sm disabled:opacity-60';
const labels = definitionsMessages.fields;

type Json = unknown;
type Row = Record<string, Json>;

/** FieldEditor edits one field of a definition: it reads the value from the draft and hands back the whole new draft. */
export function FieldEditor({ spec, draft, disabled, onChange }: Readonly<{ spec: FieldSpec; draft: Json; disabled: boolean; onChange: (next: Json) => void }>) {
  const value = getAt(draft, spec.path);

  if (spec.kind === 'text' || spec.kind === 'textarea' || spec.kind === 'select') {
    const text = typeof value === 'string' ? value : '';
    const change = (next: string) => onChange(setAt(draft, spec.path, next.length === 0 && spec.path.length > 0 ? undefined : next));
    return (
      <label className="block text-sm">
        {spec.label}
        {spec.kind === 'select' ? (
          <select aria-label={spec.label} className={box} disabled={disabled} value={text} onChange={(event) => change(event.target.value)}>
            {(spec.options ?? []).map((option) => (
              <option key={option} value={option}>
                {option.length === 0 ? labels.none : option}
              </option>
            ))}
          </select>
        ) : spec.kind === 'textarea' ? (
          <textarea aria-label={spec.label} className={`${box} font-mono`} rows={spec.path.length === 0 ? 14 : 3} disabled={disabled} value={text} onChange={(event) => change(event.target.value)} />
        ) : (
          <input aria-label={spec.label} className={box} disabled={disabled} value={text} onChange={(event) => change(event.target.value)} />
        )}
      </label>
    );
  }

  if (spec.kind === 'list') {
    const entries = Array.isArray(value) ? value.map(String) : [];
    return (
      <label className="block text-sm">
        {spec.label}
        <textarea aria-label={spec.label} className={`${box} font-mono`} rows={2} disabled={disabled} defaultValue={entries.join('\n')} onChange={(event) => onChange(setAt(draft, spec.path, listOf(event.target.value)))} />
      </label>
    );
  }

  if (spec.kind === 'steps') {
    const rows: Row[] = Array.isArray(value) ? value.map((row) => ({ ...(row as Row) })) : [];
    const update = (next: Row[]) => onChange(setAt(draft, spec.path, next));
    const patch = (index: number, key: string, entry: Json) => update(rows.map((row, position) => (position === index ? (entry === undefined || entry === '' || entry === false ? omit(row, key) : { ...row, [key]: entry }) : row)));
    return (
      <fieldset className="space-y-1">
        <legend className="text-sm">{spec.label}</legend>
        {rows.map((row, index) => (
          <div key={index} className="flex flex-wrap items-center gap-2 rounded border p-1">
            <input aria-label={`${labels.step} ${index + 1}`} className="rounded border bg-background px-2 py-1 text-sm" disabled={disabled} value={String(row.step ?? '')} onChange={(event) => patch(index, 'step', event.target.value)} />
            <label className="flex items-center gap-1 text-xs">
              <input type="checkbox" aria-label={`${labels.retryOnStatus} ${index + 1}`} disabled={disabled} checked={row.retry_on_status === true} onChange={(event) => patch(index, 'retry_on_status', event.target.checked)} />
              {labels.retryOnStatus}
            </label>
            <input aria-label={`${labels.pauseIf} ${index + 1}`} placeholder={labels.pauseIf} className="rounded border bg-background px-2 py-1 text-xs" disabled={disabled} value={String(row.pause_if ?? '')} onChange={(event) => patch(index, 'pause_if', event.target.value)} />
            <Button type="button" size="sm" variant="ghost" disabled={disabled} aria-label={`${labels.removeStep} ${index + 1}`} onClick={() => update(rows.filter((_, position) => position !== index))}>
              ✕
            </Button>
          </div>
        ))}
        <Button type="button" size="sm" variant="outline" disabled={disabled} onClick={() => update([...rows, { step: '' }])}>
          {labels.addStep}
        </Button>
      </fieldset>
    );
  }

  // modelmap: one row of models per key of a model set
  const entries = isRecord(draft) ? Object.entries(draft).filter(([key, entry]) => !MODEL_SET_META.includes(key) && Array.isArray(entry)) : [];
  return (
    <fieldset className="space-y-1">
      <legend className="text-sm">{spec.label}</legend>
      {entries.map(([key, entry]) => (
        <label key={key} className="flex flex-wrap items-center gap-2 text-sm">
          <span className="w-48 font-mono text-xs">{key}</span>
          <input aria-label={`${labels.modelKey} ${key}`} className="flex-1 rounded border bg-background px-2 py-1 text-sm" disabled={disabled} defaultValue={(entry as Json[]).map(String).join(', ')} onChange={(event) => onChange(setAt(draft, [key], listOf(event.target.value)))} />
        </label>
      ))}
    </fieldset>
  );
}

function isRecord(value: Json): value is Row {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function omit(row: Row, key: string): Row {
  const { [key]: _removed, ...kept } = row;
  void _removed;
  return kept;
}
