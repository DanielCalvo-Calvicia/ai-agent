import type { ReactNode } from 'react';
import { testingMessages } from '../testing.messages';
import { ParsedBox } from '../trace/parsed-box';

const messages = testingMessages.exchange;

/** ExchangePanel shows one message of the session: the request as it was sent (without its token), the whole response envelope and the total time. */
export function ExchangePanel({
  number,
  profile,
  text,
  request,
  httpStatus,
  envelope,
  elapsedMs,
  success,
  response,
  children,
}: Readonly<{ number: number; profile: string; text: string; request: unknown; httpStatus: number; envelope: unknown; elapsedMs: number; success: boolean; response: string; children?: ReactNode }>) {
  return (
    <article className="space-y-2 rounded-md border bg-card p-3" data-testid={`exchange-${number}`}>
      <header className="flex flex-wrap items-baseline gap-2">
        <h3 className="font-medium">{messages.heading(number, profile)}</h3>
        <span className="text-xs text-muted-foreground" data-testid={`exchange-${number}-time`}>
          {messages.time(elapsedMs)} · {messages.status(httpStatus, success)}
        </span>
      </header>
      <p className="text-sm">{text}</p>
      <p className="rounded bg-muted px-2 py-1 text-sm">
        <span className="text-xs text-muted-foreground">{messages.said}: </span>
        {response.length === 0 ? '—' : response}
      </p>
      <ParsedBox title={messages.request} value={request} />
      <ParsedBox title={messages.response} value={envelope} />
      {children}
    </article>
  );
}
