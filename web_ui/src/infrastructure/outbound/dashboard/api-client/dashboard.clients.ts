import type { AppError } from '@/domain/base/app-error';
import type { Result } from '@/domain/base/result';
import { dashboardViewPath, PROMPT_PREVIEW_PATH, promptPreviewResponseSchema, viewResponseSchema } from '@/contracts/api/v1/dashboard/dashboard.contract';
import { SWITCHES_PATH, switchStatusResponseSchema } from '@/contracts/api/v1/switches.contract';
import type {
  PreviewPromptInboundDTO,
  PreviewPromptPort,
  PromptPreviewOutboundDTO,
  ReadSwitchStatusPort,
  ReadViewInboundDTO,
  ReadViewPort,
  SwitchStatusOutboundDTO,
  ViewOutboundDTO,
} from '@/application/public/dashboard';
import { callApi } from '../../_shared/http-client/call-api';
import type { HttpTransport } from '../../_shared/http-client/http-transport';

// =============================================================================
// DASHBOARD API CLIENTS
// =============================================================================

/** ReadSwitchStatusHttpClient implements ReadSwitchStatusPort over this project's server. */
export class ReadSwitchStatusHttpClient implements ReadSwitchStatusPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(): Promise<Result<SwitchStatusOutboundDTO, AppError>> {
    return callApi(this.transport, { method: 'GET', path: SWITCHES_PATH, success: switchStatusResponseSchema });
  }
}

/** ReadViewHttpClient implements ReadViewPort over this project's server. */
export class ReadViewHttpClient implements ReadViewPort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: ReadViewInboundDTO): Promise<Result<ViewOutboundDTO, AppError>> {
    const query = input.name === undefined ? '' : `?name=${encodeURIComponent(input.name)}`;
    const answer = await callApi(this.transport, { method: 'GET', path: `${dashboardViewPath(input.view)}${query}`, success: viewResponseSchema });
    return answer.ok ? { ok: true, value: { view: answer.value.view, content: answer.value.content as ViewOutboundDTO['content'] } } : answer;
  }
}

/** PreviewPromptHttpClient implements PreviewPromptPort over this project's server. */
export class PreviewPromptHttpClient implements PreviewPromptPort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: PreviewPromptInboundDTO): Promise<Result<PromptPreviewOutboundDTO, AppError>> {
    const path = `${PROMPT_PREVIEW_PATH}?profile=${encodeURIComponent(input.profile)}&step=${encodeURIComponent(input.step)}`;
    const answer = await callApi(this.transport, { method: 'GET', path, success: promptPreviewResponseSchema });
    return answer.ok ? { ok: true, value: { prompt: answer.value.prompt, promptFile: answer.value.promptFile, changedByProfile: answer.value.changedByProfile } } : answer;
  }
}
