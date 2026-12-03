import { type AppError, createAppError } from '@/domain/base/app-error';
import type { JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import { agentDefinitionResultSchema } from '@/contracts/agent/definitions.contract';
import { ErrAgentAnswerInvalid, ErrAgentUnreachable, ErrUnauthorized } from '@/application/public/shared';
import type {
  CreatedDefinitionOutboundDTO,
  DefinitionOutboundDTO,
  DefinitionsGatewayPort,
  DependentsOutboundDTO,
  NameListOutboundDTO,
  RemovedDefinitionOutboundDTO,
} from '@/application/public/definitions';
import { errorOfStatus } from '../../_shared/agent-http/call-agent';
import type { AgentTransport } from '../../_shared/agent-http/agent-transport';
import { encodeName } from '../../_shared/agent-http/encode-name';

// =============================================================================
// DEFINITIONS GATEWAY (FETCH)
// =============================================================================

/**
 * FetchDefinitionsGateway calls the admin routes of the service with the admin token. A create is always
 * create-only (`If-None-Match: *`): the service answers 409 for a name that exists and writes nothing, so a
 * definition can never be overwritten from here, whatever the page asks.
 */
export class FetchDefinitionsGateway implements DefinitionsGatewayPort {
  constructor(
    private readonly transport: AgentTransport,
    private readonly bearer: () => string | undefined,
  ) {}

  async readDefinition(kind: string, name: string): Promise<Result<DefinitionOutboundDTO, AppError>> {
    const answer = await this.call('GET', `/admin/definitions/${encodeURIComponent(kind)}/${encodeName(name)}`);
    if (!answer.ok) return answer;
    if (answer.value.content === undefined || answer.value.content === null) return err(ErrAgentAnswerInvalid);
    return ok({ kind, name, content: answer.value.content as JsonValue });
  }

  async listNames(kind: string): Promise<Result<NameListOutboundDTO, AppError>> {
    const answer = await this.call('GET', `/admin/definitions/${encodeURIComponent(kind)}`);
    if (!answer.ok) return answer;
    return ok({ names: answer.value.names ?? [] });
  }

  async listDependents(kind: string, name: string): Promise<Result<DependentsOutboundDTO, AppError>> {
    const answer = await this.call('GET', `/admin/definitions/${encodeURIComponent(kind)}/${encodeName(name)}/dependents`);
    if (!answer.ok) return answer;
    return ok({ names: answer.value.names ?? [] });
  }

  async createDefinition(kind: string, name: string, content: JsonValue): Promise<Result<CreatedDefinitionOutboundDTO, AppError>> {
    const answer = await this.call('PUT', `/admin/definitions/${encodeURIComponent(kind)}/${encodeName(name)}`, { content }, { 'If-None-Match': '*' });
    if (!answer.ok) return answer;
    return ok({ kind, name, version: answer.value.version ?? 0 });
  }

  async removeDefinition(kind: string, name: string): Promise<Result<RemovedDefinitionOutboundDTO, AppError>> {
    const answer = await this.call('DELETE', `/admin/definitions/${encodeURIComponent(kind)}/${encodeName(name)}`);
    if (!answer.ok) return answer;
    return ok({ kind, name, version: answer.value.version ?? 0 });
  }

  private async call(method: 'GET' | 'PUT' | 'DELETE', path: string, body?: unknown, headers?: Record<string, string>) {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    let reply;
    try {
      reply = await this.transport.request({ method, path, body, bearer: token, headers });
    } catch (cause) {
      return err(createAppError(ErrAgentUnreachable.code, cause));
    }
    const parsed = agentDefinitionResultSchema.safeParse(reply.json);
    if (reply.status < 200 || reply.status >= 300) {
      const refusal = errorOfStatus(reply.status, reply.json);
      const problems = parsed.success ? (parsed.data.data.problems ?? []).filter((entry): entry is string => typeof entry === 'string') : [];
      return err(problems.length > 0 ? { ...refusal, problems } : refusal);
    }
    if (!parsed.success) return err(createAppError(ErrAgentAnswerInvalid.code, parsed.error));
    return parsed.data.data.success ? ok(parsed.data.data) : err(ErrAgentAnswerInvalid);
  }
}
