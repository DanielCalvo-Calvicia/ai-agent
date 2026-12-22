import type { AppError } from '@/domain/base/app-error';
import type { JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import { agentPromptPreviewSchema, agentViewSchema } from '@/contracts/agent/dashboard.contract';
import { ErrUnauthorized } from '@/application/public/shared';
import type { DashboardGatewayPort, PromptPreviewOutboundDTO, SwitchStatusOutboundDTO, ViewOutboundDTO } from '@/application/public/dashboard';
import { callAgent } from '../../_shared/agent-http/call-agent';
import type { AgentTransport } from '../../_shared/agent-http/agent-transport';

// =============================================================================
// DASHBOARD GATEWAY (FETCH)
// =============================================================================

/** PROBES are the routes asked, one per internal group, to find out whether the group exists: a 404 means its switch is off. */
const PROBES = [
  { group: 'dashboard', path: '/internal/dashboard/configuration' },
  { group: 'traces', path: '/internal/traces' },
  { group: 'admin', path: '/admin/definitions/default/profile' },
  { group: 'docs', path: '/openapi.json' },
] as const;

/** FetchDashboardGateway calls the dashboard routes of the service and probes which groups exist. */
export class FetchDashboardGateway implements DashboardGatewayPort {
  constructor(
    private readonly baseUrl: string,
    private readonly transport: AgentTransport,
    private readonly bearer: () => string | undefined,
  ) {}

  /** readSwitches asks `/health` and probes every group. A group answers 200 or 401 when it exists and 404 when its switch is off. Never fails: a service that is down is `healthy: false`. */
  async readSwitches(): Promise<Result<SwitchStatusOutboundDTO, AppError>> {
    const healthy = await this.probe('/health', undefined);
    const groups = [];
    for (const probe of PROBES) {
      const status = healthy === undefined ? undefined : await this.probe(probe.path, this.bearer());
      groups.push({ group: probe.group, on: status !== undefined && status !== 404 });
    }
    return ok({ agentBaseUrl: this.baseUrl, healthy: healthy === 200, groups });
  }

  async readView(view: string, name: string | undefined): Promise<Result<ViewOutboundDTO, AppError>> {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    const suffix = name === undefined ? '' : `/${encodeURIComponent(name)}`;
    const answer = await callAgent(this.transport, { method: 'GET', path: `/internal/dashboard/${encodeURIComponent(view)}${suffix}`, bearer: token }, agentViewSchema);
    if (!answer.ok) return answer;
    return ok({ view: answer.value.data.view, content: answer.value.data.content as JsonValue });
  }

  async previewPrompt(profile: string, step: string): Promise<Result<PromptPreviewOutboundDTO, AppError>> {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    const path = `/internal/dashboard/prompts/preview?profile=${encodeURIComponent(profile)}&step=${encodeURIComponent(step)}`;
    const answer = await callAgent(this.transport, { method: 'GET', path, bearer: token }, agentPromptPreviewSchema);
    if (!answer.ok) return answer;
    const content = answer.value.data.content;
    return ok({ prompt: content.prompt, promptFile: content.prompt_file ?? undefined, changedByProfile: content.changed_by_profile });
  }

  /** probe returns the status of a GET, or undefined when the service cannot be reached. */
  private async probe(path: string, bearer: string | undefined): Promise<number | undefined> {
    try {
      const reply = await this.transport.request({ method: 'GET', path, bearer, timeoutMs: 5_000 });
      return reply.status;
    } catch {
      return undefined;
    }
  }
}
