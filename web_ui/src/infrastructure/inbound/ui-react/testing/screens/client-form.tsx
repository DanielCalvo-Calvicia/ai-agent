import { useEffect } from 'react';
import type { TestingScreenPort } from '@/application/public/testing';
import { useController } from '@/infrastructure/inbound/ui-react/shared/bindings/use-controller';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { ErrorState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { testingMessages } from '../testing.messages';

const messages = testingMessages.form;
const field = 'mt-1 block w-full rounded border bg-background px-2 py-1 text-sm';

/** ClientForm is the client side of the Testing menu: the fields of a message, and the buttons to start, send, send again and end. */
export function ClientForm({ testing }: Readonly<{ testing: TestingScreenPort }>) {
  const state = useController(testing);
  const { form } = state;
  useEffect(() => {
    void testing.loadProfiles();
  }, [testing]);
  const started = state.sessionStatus === 'started';
  const sessionLine =
    state.sessionStatus === 'started' && state.sessionId !== undefined
      ? messages.sessionStarted(state.sessionId)
      : { none: messages.sessionNone, starting: messages.sessionStarting, ending: messages.sessionEnding, started: '' }[state.sessionStatus];
  const failure = state.errorCode === undefined ? undefined : (testingMessages.errors[state.errorCode] ?? errorText(state.errorCode));

  return (
    <section aria-label={messages.heading} className="space-y-3 rounded-md border bg-card p-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="font-medium">{messages.heading}</h2>
        <span className="text-sm text-muted-foreground" data-testid="session-line">
          {sessionLine}
        </span>
        <Button type="button" size="sm" disabled={state.sessionStatus !== 'none'} onClick={() => void testing.start()}>
          {messages.start}
        </Button>
        <Button type="button" size="sm" variant="outline" disabled={!started} onClick={() => void testing.end()}>
          {messages.end}
        </Button>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-sm">
          {messages.username}
          <input aria-label={messages.username} className={field} value={form.username} onChange={(event) => testing.setField('username', event.target.value)} />
        </label>
        <label className="text-sm">
          {messages.profile}
          {state.profiles.status === 'ready' ? (
            <select aria-label={messages.profile} className={field} value={form.profile} onChange={(event) => testing.setField('profile', event.target.value)}>
              <option value="">{messages.profileDefault}</option>
              {state.profiles.options.map((option) => (
                <option key={option.name} value={option.name}>
                  {option.name}
                </option>
              ))}
            </select>
          ) : (
            <input aria-label={messages.profile} className={field} value={form.profile} onChange={(event) => testing.setField('profile', event.target.value)} />
          )}
          <span className="text-xs text-muted-foreground">{state.profiles.status === 'unavailable' ? messages.profileListUnavailable : messages.profileHelp}</span>
        </label>
        <label className="text-sm">
          {messages.token}
          <input aria-label={messages.token} className={field} type="password" autoComplete="off" value={form.token} onChange={(event) => testing.setField('token', event.target.value)} />
          <span className="text-xs text-muted-foreground">{messages.tokenHelp}</span>
        </label>
        <label className="text-sm">
          {messages.returnMode}
          <select aria-label={messages.returnMode} className={field} value={form.returnMode} onChange={(event) => testing.setField('returnMode', event.target.value)}>
            <option value="default">{messages.returnDefault}</option>
            <option value="text">{messages.returnText}</option>
            <option value="full">{messages.returnFull}</option>
          </select>
        </label>
        <label className="text-sm md:col-span-2">
          {messages.inputs}
          <textarea aria-label={messages.inputs} className={`${field} font-mono`} rows={2} value={form.inputsText} onChange={(event) => testing.setField('inputsText', event.target.value)} />
        </label>
        <label className="text-sm">
          {messages.pauseId}
          <input aria-label={messages.pauseId} className={field} value={form.pauseId} onChange={(event) => testing.setField('pauseId', event.target.value)} />
          <span className="text-xs text-muted-foreground">{messages.pauseHelp}</span>
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={form.speakMovements} onChange={(event) => testing.setSpeakMovements(event.target.checked)} />
          {messages.speak}
        </label>
      </div>
      {state.awaitingUserInput ? <p className="text-sm">{messages.awaiting}</p> : null}
      <label className="block text-sm">
        {messages.message}
        <textarea aria-label={messages.message} className={field} rows={3} value={form.message} onChange={(event) => testing.setField('message', event.target.value)} />
      </label>
      <div className="flex gap-2">
        <Button type="button" disabled={!started || state.sending} onClick={() => void testing.send()}>
          {state.sending ? messages.sending : messages.send}
        </Button>
        <Button type="button" variant="outline" disabled={!started || state.sending || state.entries.length === 0} onClick={() => void testing.send(true)}>
          {messages.sendAgain}
        </Button>
      </div>
      {failure === undefined ? null : <ErrorState text={failure} code={state.errorCode} />}
    </section>
  );
}
