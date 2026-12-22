import type { DefinitionFormScreenPort } from '@/application/public/definitions';
import { isEditableKind, newDefinitionKind, taggedName } from '@/application/public/definitions';
import { useController } from '@/infrastructure/inbound/ui-react/shared/bindings/use-controller';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { ErrorState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { definitionsMessages } from './definitions.messages';
import { FIELDS_BY_KIND } from './definition-fields';
import { FieldEditor } from './field-editor';

const messages = definitionsMessages.form;

/** DefinitionForm is the form of a new tagged version: the fields of the kind, the tag that is typed, the chain and the result. It only renders what its controller gives. */
export function DefinitionForm({ form, onClose }: Readonly<{ form: DefinitionFormScreenPort; onClose: () => void }>) {
  const state = useController(form);
  if (state.pack === undefined || state.kind === undefined || state.name === undefined) return null;
  const pack = state.pack;
  const kind = state.kind;
  const name = state.name;
  const disabled = state.status === 'unavailable' || state.status === 'saving' || state.status === 'loading';
  const specs = FIELDS_BY_KIND[kind] ?? [];
  const parsed = newDefinitionKind(kind);
  const editable = parsed.ok && isEditableKind(parsed.value);
  const savedAs = state.tag.length > 0 && state.tagErrorCode === undefined ? taggedName(kind, name, state.tag as never) : undefined;

  return (
    <section aria-label={messages.heading(pack, kind, name)} className="space-y-3 rounded-md border bg-card p-3" data-testid="definition-form">
      <div className="flex items-center justify-between">
        <h3 className="font-medium">{messages.heading(pack, kind, name)}</h3>
        <Button type="button" size="sm" variant="ghost" onClick={onClose}>
          {messages.close}
        </Button>
      </div>
      {state.status === 'unavailable' ? <UnavailableState text={definitionsMessages.unavailable} /> : null}
      {state.status === 'loading' ? <p className="text-sm text-muted-foreground">{messages.loading}</p> : null}
      {state.draft === undefined ? null : (
        <>
          <div className="space-y-2" aria-label={messages.fields}>
            {specs.map((spec) => (
              <FieldEditor key={`${kind}/${name}/${spec.id}`} spec={spec} draft={state.draft} disabled={disabled || !editable} onChange={(next) => form.setDraft(next as never)} />
            ))}
          </div>
          <details className="rounded border">
            <summary className="cursor-pointer px-2 py-1 text-sm">{messages.other}</summary>
            <pre className="max-h-72 overflow-auto px-2 pb-2 text-xs whitespace-pre-wrap" data-testid="draft-json">
              {typeof state.draft === 'string' ? state.draft : JSON.stringify(state.draft, null, 2)}
            </pre>
          </details>
          <label className="block text-sm">
            {messages.tag}
            <input aria-label={messages.tag} className="mt-1 block w-48 rounded border bg-background px-2 py-1 text-sm" disabled={disabled} value={state.tag} onChange={(event) => form.setTag(event.target.value)} />
            <span className="text-xs text-muted-foreground">{messages.tagHelp}</span>
          </label>
          {state.tagErrorCode === undefined ? null : <ErrorState text={errorText(state.tagErrorCode)} code={state.tagErrorCode} />}
          {savedAs === undefined ? null : <p className="text-sm">{messages.willBe(savedAs)}</p>}
          <div className="space-y-1">
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" aria-label={messages.chain} disabled={disabled} checked={state.withChain} onChange={(event) => form.setWithChain(event.target.checked)} />
              {messages.chain}
            </label>
            <p className="text-xs text-muted-foreground">{messages.chainHelp}</p>
            {state.dependents.length === 0 ? (
              <p className="text-xs text-muted-foreground">{messages.nothingUses}</p>
            ) : (
              <ul className="list-disc pl-5 text-xs" data-testid="dependents">
                {state.dependents.map((entry) => (
                  <li key={entry}>{entry}</li>
                ))}
              </ul>
            )}
          </div>
          <Button type="button" disabled={disabled || state.tag.length === 0} onClick={() => void form.save()}>
            {state.status === 'saving' ? messages.saving : messages.save}
          </Button>
        </>
      )}
      {state.status === 'saved' ? (
        <div role="status" className="text-sm" data-testid="saved">
          <p>{messages.saved}</p>
          <ul className="list-disc pl-5 font-mono text-xs">
            {state.created.map((entry) => (
              <li key={`${entry.kind}/${entry.name}`}>{entry.file}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {state.status === 'failed' ? (
        <div className="space-y-1" data-testid="failure">
          <ErrorState text={state.errorCode === 'DefinitionExists' ? messages.exists : errorText(state.errorCode)} code={state.errorCode} />
          {state.problems.length === 0 ? null : (
            <div className="text-sm">
              <p>{messages.problems}</p>
              <ul className="list-disc pl-5 text-xs" data-testid="problems">
                {state.problems.map((problem, index) => (
                  <li key={index}>{problem}</li>
                ))}
              </ul>
            </div>
          )}
          {state.rolledBack.length === 0 ? null : (
            <div className="text-sm">
              <p>{messages.rolledBack}</p>
              <ul className="list-disc pl-5 font-mono text-xs" data-testid="rolled-back">
                {state.rolledBack.map((entry) => (
                  <li key={entry}>{entry}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
