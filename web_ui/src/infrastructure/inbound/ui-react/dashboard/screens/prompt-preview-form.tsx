import { useState } from 'react';
import type { PreviewPromptPort, PromptPreviewOutboundDTO } from '@/application/public/dashboard';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { ErrorState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { dashboardMessages } from '../dashboard.messages';

const messages = dashboardMessages.preview;

/** PromptPreviewForm asks for the final system prompt of a step of a profile and shows it. It holds the two names the user typed and calls the port. */
export function PromptPreviewForm({ preview }: Readonly<{ preview: PreviewPromptPort }>) {
  const [profile, setProfile] = useState('');
  const [step, setStep] = useState('');
  const [result, setResult] = useState<PromptPreviewOutboundDTO | undefined>(undefined);
  const [failure, setFailure] = useState<string | undefined>(undefined);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    const answer = await preview.execute({ profile, step });
    setBusy(false);
    setResult(answer.ok ? answer.value : undefined);
    setFailure(answer.ok ? undefined : (answer.error.cause as { code?: string } | undefined)?.code ?? answer.error.code);
  }

  return (
    <section aria-label={messages.heading} className="rounded-md border bg-card p-3">
      <h3 className="font-medium">{messages.heading}</h3>
      <p className="mb-2 text-sm text-muted-foreground">{messages.help}</p>
      <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
        <label className="text-sm">
          {messages.profile}
          <input className="mt-1 block rounded border bg-background px-2 py-1" value={profile} onChange={(event) => setProfile(event.target.value)} />
        </label>
        <label className="text-sm">
          {messages.step}
          <input className="mt-1 block rounded border bg-background px-2 py-1" value={step} onChange={(event) => setStep(event.target.value)} />
        </label>
        <Button type="submit" size="sm" disabled={busy}>
          {messages.submit}
        </Button>
      </form>
      {failure === undefined ? null : <ErrorState text={errorText(failure)} code={failure} />}
      {result === undefined ? null : (
        <div className="mt-2">
          <p className="text-xs text-muted-foreground">
            {messages.file}: {result.promptFile ?? '—'} · {messages.changed}: {result.changedByProfile ? messages.yes : messages.no}
          </p>
          <pre data-testid="prompt-preview" className="mt-1 max-h-[32rem] overflow-auto rounded bg-muted p-2 text-xs whitespace-pre-wrap">
            {result.prompt}
          </pre>
        </div>
      )}
    </section>
  );
}
