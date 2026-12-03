import type { AppError } from '@/domain/base/app-error';
import type { Result } from '@/domain/base/result';
import { endSessionResponseSchema, END_SESSION_PATH, sendMessageResponseSchema, SEND_MESSAGE_PATH, startSessionResponseSchema, START_SESSION_PATH } from '@/contracts/api/v1/sessions/sessions.contract';
import type {
  EndSessionInboundDTO,
  EndSessionOutboundDTO,
  EndSessionPort,
  SendMessageInboundDTO,
  SendMessageOutboundDTO,
  SendMessagePort,
  StartSessionInboundDTO,
  StartSessionOutboundDTO,
  StartSessionPort,
} from '@/application/public/testing';
import { callApi } from '../../_shared/http-client/call-api';
import type { HttpTransport } from '../../_shared/http-client/http-transport';

// =============================================================================
// TESTING API CLIENTS
// =============================================================================

/** StartSessionHttpClient implements StartSessionPort over this project's server. */
export class StartSessionHttpClient implements StartSessionPort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: StartSessionInboundDTO): Promise<Result<StartSessionOutboundDTO, AppError>> {
    const answer = await callApi(this.transport, { method: 'POST', path: START_SESSION_PATH, body: input, success: startSessionResponseSchema });
    return answer.ok ? { ok: true, value: { ...answer.value, request: answer.value.request as StartSessionOutboundDTO['request'], envelope: answer.value.envelope as StartSessionOutboundDTO['envelope'] } } : answer;
  }
}

/** SendMessageHttpClient implements SendMessagePort over this project's server; the token goes in the body to the server and no further. */
export class SendMessageHttpClient implements SendMessagePort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: SendMessageInboundDTO): Promise<Result<SendMessageOutboundDTO, AppError>> {
    const answer = await callApi(this.transport, { method: 'POST', path: SEND_MESSAGE_PATH, body: input, success: sendMessageResponseSchema });
    return answer.ok
      ? { ok: true, value: { ...answer.value, request: answer.value.request as SendMessageOutboundDTO['request'], envelope: answer.value.envelope as SendMessageOutboundDTO['envelope'], pauseId: answer.value.pauseId } }
      : answer;
  }
}

/** EndSessionHttpClient implements EndSessionPort over this project's server. */
export class EndSessionHttpClient implements EndSessionPort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: EndSessionInboundDTO): Promise<Result<EndSessionOutboundDTO, AppError>> {
    const answer = await callApi(this.transport, { method: 'POST', path: END_SESSION_PATH, body: input, success: endSessionResponseSchema });
    return answer.ok ? { ok: true, value: { ...answer.value, envelope: answer.value.envelope as EndSessionOutboundDTO['envelope'] } } : answer;
  }
}
