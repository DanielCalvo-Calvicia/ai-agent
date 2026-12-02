import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err, ok } from '../../../domain/base/result';
import { newSessionId } from '../../../domain/testing/value-objects/session-id';
import type { EndSessionInboundDTO } from '../../dtos/testing/end-session.inbound';
import type { EndSessionOutboundDTO } from '../../dtos/testing/end-session.outbound';
import { ErrEndSessionFailed, ErrUserIdInvalid } from '../../errors/testing';
import type { EndSessionPort } from '../../ports/inbound/testing/end-session.port';
import type { AgentPublicGatewayPort } from '../../ports/outbound/testing/agent-public-gateway.port';
import type { ClockPort } from '../../ports/outbound/shared/clock.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';

// =============================================================================
// END SESSION SERVICE
// =============================================================================

/** EndSessionService ends a session through the public route. */
export class EndSessionService implements EndSessionPort {
  constructor(
    private readonly gateway: AgentPublicGatewayPort,
    private readonly clock: ClockPort,
    private readonly logger: LoggerPort,
  ) {}

  async execute(input: EndSessionInboundDTO): Promise<Result<EndSessionOutboundDTO, AppError>> {
    if (input.userId.length < 3 || input.userId.length > 128) return err(ErrUserIdInvalid);
    const sessionId = newSessionId(input.sessionId);
    if (!sessionId.ok) return err(sessionId.error);
    const started = this.clock.nowMilliseconds();
    const answer = await this.gateway.endSession({ user_id: input.userId, session_id: sessionId.value });
    const elapsedMs = Math.round(this.clock.nowMilliseconds() - started);
    if (!answer.ok) {
      this.logger.warn('session.end_failed', { code: answer.error.code });
      return err(joinErrors(ErrEndSessionFailed, answer.error));
    }
    this.logger.info('session.ended', { elapsedMs });
    return ok({ httpStatus: answer.value.httpStatus, envelope: answer.value.envelope, elapsedMs });
  }
}
