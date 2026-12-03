import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err, ok } from '../../../domain/base/result';
import type { StartSessionInboundDTO } from '../../dtos/testing/start-session.inbound';
import type { StartSessionOutboundDTO } from '../../dtos/testing/start-session.outbound';
import { ErrAgentAnswerInvalid } from '../../errors/shared';
import { ErrStartSessionFailed, ErrUserIdInvalid, ErrUsernameRequired } from '../../errors/testing';
import { dataOf, textOf } from '../../mappers/testing/envelope.mapper';
import type { StartSessionPort } from '../../ports/inbound/testing/start-session.port';
import type { AgentPublicGatewayPort } from '../../ports/outbound/testing/agent-public-gateway.port';
import type { ClockPort } from '../../ports/outbound/shared/clock.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';

// =============================================================================
// START SESSION SERVICE
// =============================================================================

/** StartSessionService starts a session through the public route with the body the page built. */
export class StartSessionService implements StartSessionPort {
  constructor(
    private readonly gateway: AgentPublicGatewayPort,
    private readonly clock: ClockPort,
    private readonly logger: LoggerPort,
  ) {}

  async execute(input: StartSessionInboundDTO): Promise<Result<StartSessionOutboundDTO, AppError>> {
    if (input.userId.length < 3 || input.userId.length > 128) return err(ErrUserIdInvalid);
    if (input.username.trim().length === 0) return err(ErrUsernameRequired);
    const email = input.email?.trim() ?? '';
    const sessionName = input.sessionName?.trim() ?? '';
    const body = {
      user_id: input.userId,
      username: input.username,
      ...(email.length > 0 ? { email } : {}),
      ...(sessionName.length > 0 ? { session_name: sessionName } : {}),
    };
    const started = this.clock.nowMilliseconds();
    const answer = await this.gateway.startSession(body);
    const elapsedMs = Math.round(this.clock.nowMilliseconds() - started);
    if (!answer.ok) {
      this.logger.warn('session.start_failed', { code: answer.error.code });
      return err(joinErrors(ErrStartSessionFailed, answer.error));
    }
    const sessionId = textOf(dataOf(answer.value.envelope), 'session_id');
    if (sessionId === undefined || sessionId.length === 0) return err(joinErrors(ErrStartSessionFailed, ErrAgentAnswerInvalid));
    this.logger.info('session.started', { elapsedMs });
    return ok({ sessionId, userId: input.userId, request: body, httpStatus: answer.value.httpStatus, envelope: answer.value.envelope, elapsedMs });
  }
}
