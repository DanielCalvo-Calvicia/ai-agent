import { useEffect, useState } from 'react';
import { packsOf, type ReadViewPort } from '@/application/public/dashboard';
import type { DefinitionFormScreenPort, ListDefinitionNamesPort, ReadDefinitionPort } from '@/application/public/definitions';
import { DEFINITION_KINDS, isEditableKind, isTaggedName, newDefinitionKind } from '@/application/public/definitions';
import { useController } from '@/infrastructure/inbound/ui-react/shared/bindings/use-controller';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { ErrorState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { DefinitionForm } from './definition-form';
import { definitionsMessages } from './definitions.messages';

const messages = definitionsMessages;

/** DEFAULT_PACK is the pack the panel starts on: the one every service has (ADR-025). */
const DEFAULT_PACK = 'default';

interface NamesState {
  readonly status: 'loading' | 'ready' | 'unavailable' | 'failed';
  readonly names: readonly string[];
  readonly code?: string;
}

/** DefinitionsPanel is the Definitions tab: pick a pack and a kind, see its definitions, make a new tagged version of one, view a read-only one or remove a version made here. */
export function DefinitionsPanel({ form, names, read, packs }: Readonly<{ form: DefinitionFormScreenPort; names: ListDefinitionNamesPort; read: ReadDefinitionPort; packs: ReadViewPort }>) {
  const [pack, setPack] = useState<string>(DEFAULT_PACK);
  const [packNames, setPackNames] = useState<readonly string[]>([]);
  const [kind, setKind] = useState<string>('profile');
  const [list, setList] = useState<NamesState>({ status: 'loading', names: [] });
  const [refresh, setRefresh] = useState(0);
  const [confirming, setConfirming] = useState<string | undefined>(undefined);
  const [viewing, setViewing] = useState<{ name: string; content: unknown } | undefined>(undefined);
  const [note, setNote] = useState('');
  const [removalFailure, setRemovalFailure] = useState<{ text: string; code: string | undefined } | undefined>(undefined);
  const formState = useController(form);
  const saved = formState.status === 'saved';

  useEffect(() => {
    let current = true;
    void packs.execute({ view: 'profiles' }).then((answer) => {
      if (current && answer.ok) setPackNames(packsOf(answer.value.content));
    });
    return () => {
      current = false;
    };
  }, [packs]);

  useEffect(() => {
    let current = true;
    void names.execute({ pack, kind }).then((answer) => {
      if (!current) return;
      if (answer.ok) return setList({ status: 'ready', names: answer.value.names });
      const root = (answer.error.cause as { code?: string } | undefined)?.code ?? answer.error.code;
      setList({ status: root === 'SwitchOff' ? 'unavailable' : 'failed', names: [], code: root });
    });
    return () => {
      current = false;
    };
  }, [names, pack, kind, refresh, saved]);

  const parsed = newDefinitionKind(kind);
  const editable = parsed.ok && isEditableKind(parsed.value);
  const off = list.status === 'unavailable';

  function changePack(next: string) {
    setPack(next);
    setViewing(undefined);
    setNote('');
    setRemovalFailure(undefined);
  }

  async function view(name: string) {
    const answer = await read.execute({ pack, kind, name });
    setViewing(answer.ok ? { name, content: answer.value.content } : undefined);
  }

  async function remove(name: string) {
    setConfirming(undefined);
    await form.remove(pack, kind, name);
    const after = form.getState();
    if (after.status === 'failed' || after.status === 'unavailable') {
      setNote('');
      setRemovalFailure({ text: after.status === 'unavailable' ? messages.unavailable : errorText(after.errorCode), code: after.errorCode });
    } else {
      setRemovalFailure(undefined);
      setNote(messages.removed(name));
    }
    setRefresh((count) => count + 1);
  }

  return (
    <div className="space-y-3" data-testid="definitions-panel">
      <p className="text-sm text-muted-foreground">{messages.intro}</p>
      {off ? <UnavailableState text={messages.unavailable} /> : null}
      <label className="block text-sm">
        {messages.pack}
        {packNames.length > 0 ? (
          <select aria-label={messages.pack} className="mt-1 block rounded border bg-background px-2 py-1 text-sm" value={pack} onChange={(event) => changePack(event.target.value)}>
            {packNames.includes(pack) ? null : <option value={pack}>{pack}</option>}
            {packNames.map((entry) => (
              <option key={entry} value={entry}>
                {entry}
              </option>
            ))}
          </select>
        ) : (
          <input aria-label={messages.pack} className="mt-1 block rounded border bg-background px-2 py-1 text-sm" value={pack} onChange={(event) => changePack(event.target.value)} />
        )}
        <span className="text-xs text-muted-foreground">{messages.packHelp}</span>
      </label>
      <label className="block text-sm">
        {messages.kind}
        <select
          aria-label={messages.kind}
          className="mt-1 block rounded border bg-background px-2 py-1 text-sm"
          value={kind}
          onChange={(event) => {
            setKind(event.target.value);
            setViewing(undefined);
            setNote('');
            setRemovalFailure(undefined);
          }}
        >
          {DEFINITION_KINDS.map((entry) => (
            <option key={entry} value={entry}>
              {messages.kinds[entry]}
            </option>
          ))}
        </select>
      </label>
      {editable ? null : <p className="text-sm text-muted-foreground">{messages.readOnlyNote}</p>}
      {list.status === 'failed' ? <ErrorState text={errorText(list.code)} code={list.code} /> : null}
      {list.status === 'ready' ? (
        <section aria-label={messages.names} className="rounded-md border bg-card p-3">
          <h3 className="mb-1 font-medium">{messages.names}</h3>
          {list.names.length === 0 ? <p className="text-sm text-muted-foreground">{messages.noNames}</p> : null}
          <ul className="divide-y">
            {list.names.map((name) => {
              const tagged = isTaggedName(kind, name);
              return (
                <li key={name} className="flex flex-wrap items-center gap-2 py-1 text-sm" data-testid={`definition-${name}`}>
                  <span className="font-mono">{name}</span>
                  {tagged ? <span className="text-xs text-muted-foreground">({messages.tagged})</span> : null}
                  {editable ? (
                    <Button type="button" size="sm" variant="outline" onClick={() => void form.open(pack, kind, name)}>
                      {messages.newVersion}
                    </Button>
                  ) : (
                    <Button type="button" size="sm" variant="outline" onClick={() => void view(name)}>
                      {messages.view}
                    </Button>
                  )}
                  {editable && tagged ? (
                    confirming === name ? (
                      <>
                        <Button type="button" size="sm" variant="destructive" onClick={() => void remove(name)}>
                          {messages.confirmRemove}
                        </Button>
                        <Button type="button" size="sm" variant="ghost" onClick={() => setConfirming(undefined)}>
                          {messages.cancel}
                        </Button>
                      </>
                    ) : (
                      <Button type="button" size="sm" variant="ghost" onClick={() => setConfirming(name)}>
                        {messages.remove}
                      </Button>
                    )
                  ) : null}
                </li>
              );
            })}
          </ul>
          {note.length === 0 ? null : <p className="mt-1 text-xs text-muted-foreground">{note}</p>}
          {removalFailure === undefined ? null : <ErrorState text={removalFailure.text} code={removalFailure.code} />}
        </section>
      ) : null}
      {viewing === undefined ? null : (
        <section className="rounded-md border bg-card p-3" data-testid="definition-view">
          <h3 className="font-medium">{viewing.name}</h3>
          <pre className="max-h-96 overflow-auto text-xs whitespace-pre-wrap">{typeof viewing.content === 'string' ? viewing.content : JSON.stringify(viewing.content, null, 2)}</pre>
        </section>
      )}
      {formState.kind === undefined ? null : <DefinitionForm form={form} onClose={() => form.close()} />}
    </div>
  );
}
