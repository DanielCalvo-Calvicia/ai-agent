import { type AppError, createAppError } from '@/domain/base/app-error';
import type { JsonObject, JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import type { AgentPublicGatewayPort } from '@/application/ports/outbound/testing/agent-public-gateway.port';
import type { AgentAnswerOutboundDTO } from '@/application/dtos/testing/agent-answer.outbound';
import type { TraceGatewayPort } from '@/application/ports/outbound/trace/trace-gateway.port';
import type { TraceStreamPort } from '@/application/ports/outbound/trace/trace-stream.port';
import type { TraceStreamListenerOutboundDTO } from '@/application/dtos/trace/trace-stream-listener.outbound';
import type { TraceEventOutboundDTO } from '@/application/dtos/trace/trace-event.outbound';
import type { TraceEventsOutboundDTO } from '@/application/dtos/trace/trace-events.outbound';
import type { DashboardGatewayPort } from '@/application/ports/outbound/dashboard/dashboard-gateway.port';
import type { DefinitionsGatewayPort } from '@/application/ports/outbound/definitions/definitions-gateway.port';
import type { ClockPort } from '@/application/ports/outbound/shared/clock.port';
import type { IdGeneratorPort } from '@/application/ports/outbound/shared/id-generator.port';
import type { LoggerPort } from '@/application/ports/outbound/shared/logger.port';
import { ErrAgentUnreachable, ErrDefinitionExists, ErrNotFound, ErrSwitchOff } from '@/application/errors/shared';
import type { SwitchStatusOutboundDTO } from '@/application/dtos/dashboard/switch-status.outbound';
import type { TraceListOutboundDTO } from '@/application/dtos/trace/trace-list.outbound';
import type { ForgetTracesOutboundDTO } from '@/application/dtos/trace/forget-traces.outbound';
import type { ViewOutboundDTO } from '@/application/dtos/dashboard/view.outbound';
import type { PromptPreviewOutboundDTO } from '@/application/dtos/dashboard/prompt-preview.outbound';
import type { DefinitionOutboundDTO } from '@/application/dtos/definitions/definition.outbound';
import type { NameListOutboundDTO } from '@/application/dtos/definitions/name-list.outbound';
import type { DependentsOutboundDTO } from '@/application/dtos/definitions/dependents.outbound';
import type { CreatedDefinitionOutboundDTO } from '@/application/dtos/definitions/created-definition.outbound';
import type { RemovedDefinitionOutboundDTO } from '@/application/dtos/definitions/removed-definition.outbound';

// In-memory fakes of the outbound ports, shared by the tests of the application layer.

export class FakeClock implements ClockPort {
  private now = 0;
  constructor(private readonly step = 250) {}
  nowMilliseconds(): number {
    this.now += this.step;
    return this.now;
  }
}

export class FakeIds implements IdGeneratorPort {
  private count = 0;
  newId(): string {
    this.count += 1;
    return `id-${this.count}`;
  }
}

export class FakeLogger implements LoggerPort {
  readonly lines: { level: string; event: string; fields: Record<string, string | number | boolean> }[] = [];
  info(event: string, fields: Readonly<Record<string, string | number | boolean>> = {}): void {
    this.lines.push({ level: 'info', event, fields });
  }
  warn(event: string, fields: Readonly<Record<string, string | number | boolean>> = {}): void {
    this.lines.push({ level: 'warn', event, fields });
  }
  error(event: string, fields: Readonly<Record<string, string | number | boolean>> = {}): void {
    this.lines.push({ level: 'error', event, fields });
  }
}

export const envelope = (data: Record<string, unknown>, status = 'success'): JsonValue => ({ action: 'x', status, status_code: 200, message: '', data, timestamp: 't' }) as JsonValue;

export class FakePublicGateway implements AgentPublicGatewayPort {
  readonly started: JsonObject[] = [];
  readonly sent: JsonObject[] = [];
  readonly ended: JsonObject[] = [];
  failWith: AppError | undefined;
  messageData: Record<string, unknown> = { success: true, response: 'hola', awaiting_user_input: false };
  /** delay lets a test see the state while a call is in flight. */
  gate: Promise<void> | undefined;

  async startSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    this.started.push(body);
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ httpStatus: 200, envelope: envelope({ success: true, session_id: 'sess-1' }) });
  }

  async sendMessage(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    this.sent.push(body);
    if (this.gate !== undefined) await this.gate;
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ httpStatus: 200, envelope: envelope(this.messageData) });
  }

  async endSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    this.ended.push(body);
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ httpStatus: 200, envelope: envelope({ success: true }) });
  }
}

export class FakeTraceStream implements TraceStreamPort {
  readonly opened: { traceId: string; afterSeq: number; listener: TraceStreamListenerOutboundDTO; closed: boolean }[] = [];
  open(traceId: string, afterSeq: number, listener: TraceStreamListenerOutboundDTO): () => void {
    const entry = { traceId, afterSeq, listener, closed: false };
    this.opened.push(entry);
    return () => {
      entry.closed = true;
    };
  }
  get last() {
    return this.opened[this.opened.length - 1];
  }
}

export const wireEvent = (seq: number, type: string, node: string, step: string, data: Record<string, unknown> = {}, traceId = 'msg-1'): TraceEventOutboundDTO => ({
  traceId,
  seq,
  tMs: seq * 10,
  type,
  step,
  attempt: step === '' ? 0 : 1,
  node,
  data,
});

export class FakeTraceGateway implements TraceGatewayPort {
  events: TraceEventOutboundDTO[] = [];
  forgotten: (string | undefined)[] = [];
  failWith: AppError | undefined;
  async listTraces(sessionId: string | undefined): Promise<Result<TraceListOutboundDTO, AppError>> {
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ traces: [{ traceId: 'msg-1', sessionId: sessionId ?? 'sess-1', profile: 'special', startedAt: 't', status: 'ended', events: this.events.length }] });
  }
  async readTrace(_traceId: string, afterSeq: number): Promise<Result<TraceEventsOutboundDTO, AppError>> {
    if (this.failWith !== undefined) return err(this.failWith);
    const events = this.events.filter((event) => event.seq > afterSeq);
    return ok({ events, ended: true, lastSeq: events.length === 0 ? afterSeq : events[events.length - 1].seq });
  }
  async forgetTraces(traceId: string | undefined): Promise<Result<ForgetTracesOutboundDTO, AppError>> {
    if (this.failWith !== undefined) return err(this.failWith);
    this.forgotten.push(traceId);
    return ok({ count: traceId === undefined ? 5 : 1 });
  }
}

export class FakeDashboardGateway implements DashboardGatewayPort {
  readonly viewCalls: { view: string; name: string | undefined }[] = [];
  failWith: AppError | undefined;
  /** held makes readView wait, so a test can answer calls out of order. */
  holds: Array<() => void> = [];
  hold = false;

  async readSwitches(): Promise<Result<SwitchStatusOutboundDTO, AppError>> {
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({
      agentBaseUrl: 'http://127.0.0.1:7998',
      healthy: true,
      groups: [
        { group: 'dashboard', on: true },
        { group: 'traces', on: true },
        { group: 'admin', on: false },
        { group: 'docs', on: false },
      ],
    });
  }

  async readView(view: string, name: string | undefined): Promise<Result<ViewOutboundDTO, AppError>> {
    this.viewCalls.push({ view, name });
    if (this.hold) await new Promise<void>((resolve) => this.holds.push(resolve));
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ view, content: { name: name ?? null, rows: [view] } });
  }

  async previewPrompt(profile: string, step: string): Promise<Result<PromptPreviewOutboundDTO, AppError>> {
    if (this.failWith !== undefined) return err(this.failWith);
    return ok({ prompt: `prompt of ${profile}/${step}`, promptFile: 'prompts/x.txt', changedByProfile: false });
  }
}

export const ErrRefused = createAppError('Refused');

/** FakeDefinitionsGateway keeps definitions in memory, by pack, and behaves like the admin routes: a create-only request never replaces. */
export class FakeDefinitionsGateway implements DefinitionsGatewayPort {
  /** store holds `<pack>/<kind>/<name>`. */
  readonly store = new Map<string, JsonValue>();
  /** dependents is answered by `<kind>/<name>` (inside whatever pack is asked). */
  readonly dependents = new Map<string, string[]>();
  /** log lists the calls as `<verb> <kind>/<name>`; packsAsked lists the pack of each call, in order. */
  readonly log: string[] = [];
  readonly packsAsked: string[] = [];
  refuseCreate = new Map<string, AppError>();
  refuseRemove = new Set<string>();
  switchOff = false;

  put(kind: string, name: string, content: JsonValue, pack = 'default'): this {
    this.store.set(`${pack}/${kind}/${name}`, content);
    return this;
  }

  async readDefinition(pack: string, kind: string, name: string): Promise<Result<DefinitionOutboundDTO, AppError>> {
    this.packsAsked.push(pack);
    if (this.switchOff) return err(ErrSwitchOff);
    const content = this.store.get(`${pack}/${kind}/${name}`);
    if (content === undefined) return err(ErrNotFound);
    return ok({ pack, kind, name, content });
  }

  async listNames(pack: string, kind: string): Promise<Result<NameListOutboundDTO, AppError>> {
    this.packsAsked.push(pack);
    if (this.switchOff) return err(ErrSwitchOff);
    const prefix = `${pack}/${kind}/`;
    return ok({ names: [...this.store.keys()].filter((key) => key.startsWith(prefix)).map((key) => key.slice(prefix.length)) });
  }

  async listDependents(pack: string, kind: string, name: string): Promise<Result<DependentsOutboundDTO, AppError>> {
    this.packsAsked.push(pack);
    if (this.switchOff) return err(ErrSwitchOff);
    return ok({ names: this.dependents.get(`${kind}/${name}`) ?? [] });
  }

  async createDefinition(pack: string, kind: string, name: string, content: JsonValue): Promise<Result<CreatedDefinitionOutboundDTO, AppError>> {
    this.log.push(`create ${kind}/${name}`);
    this.packsAsked.push(pack);
    if (this.switchOff) return err(ErrSwitchOff);
    const refusal = this.refuseCreate.get(`${kind}/${name}`);
    if (refusal !== undefined) return err(refusal);
    if (this.store.has(`${pack}/${kind}/${name}`)) return err(ErrDefinitionExists);
    this.store.set(`${pack}/${kind}/${name}`, content);
    return ok({ pack, kind, name, version: this.store.size });
  }

  async removeDefinition(pack: string, kind: string, name: string): Promise<Result<RemovedDefinitionOutboundDTO, AppError>> {
    this.log.push(`remove ${kind}/${name}`);
    this.packsAsked.push(pack);
    if (this.switchOff) return err(ErrSwitchOff);
    if (this.refuseRemove.has(`${kind}/${name}`)) return err(ErrRefused);
    if (!this.store.delete(`${pack}/${kind}/${name}`)) return err(ErrNotFound);
    return ok({ pack, kind, name, version: this.store.size });
  }
}

export { ErrAgentUnreachable, ErrDefinitionExists, ErrSwitchOff };
