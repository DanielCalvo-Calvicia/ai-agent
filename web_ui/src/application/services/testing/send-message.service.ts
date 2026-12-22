import { type AppError, joinErrors } from '../../../domain/base/app-error';
import type { JsonObject, JsonValue } from '../../../domain/base/json-value';
import { type Result, err, ok } from '../../../domain/base/result';
import { newMessageText } from '../../../domain/testing/value-objects/message-text';
import { newPauseId } from '../../../domain/testing/value-objects/pause-id';
import { newProfileName } from '../../../domain/testing/value-objects/profile-name';
import { newSessionId } from '../../../domain/testing/value-objects/session-id';
import type { SendMessageInboundDTO } from '../../dtos/testing/send-message.inbound';
import type { SendMessageOutboundDTO } from '../../dtos/testing/send-message.outbound';
import { ErrProfileRequired, ErrUserIdInvalid, ErrSendMessageFailed } from '../../errors/testing';
import { dataOf, flagOf, textOf } from '../../mappers/testing/envelope.mapper';
import type { SendMessagePort } from '../../ports/inbound/testing/send-message.port';
import type { AgentPublicGatewayPort } from '../../ports/outbound/testing/agent-public-gateway.port';
import type { ClockPort } from '../../ports/outbound/shared/clock.port';
import type { IdGeneratorPort } from '../../ports/outbound/shared/id-generator.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';

// =============================================================================
// SEND MESSAGE SERVICE
// =============================================================================

/**
 * SendMessageService builds the body of `/session/message` from what the page gives (the profile is compulsory, written `<pack>-<profile>`), adds only `client` and
 * `request_id`, measures the time of the call and returns the envelope untouched. The request it returns for the
 * page to show has no `token`; the token is in the body that goes to the service and nowhere else.
 */
export class SendMessageService implements SendMessagePort {
  constructor(
    private readonly gateway: AgentPublicGatewayPort,
    private readonly clock: ClockPort,
    private readonly ids: IdGeneratorPort,
    private readonly logger: LoggerPort,
  ) {}

  async execute(input: SendMessageInboundDTO): Promise<Result<SendMessageOutboundDTO, AppError>> {
    if (input.userId.length < 3 || input.userId.length > 128) return err(ErrUserIdInvalid);
    const sessionId = newSessionId(input.sessionId);
    if (!sessionId.ok) return err(sessionId.error);
    const message = newMessageText(input.message);
    if (!message.ok) return err(message.error);
    // The service refuses a message with no profile (PROFILE_REQUIRED) and has no default one: nothing is sent without it.
    if (input.profile === undefined || input.profile.trim().length === 0) return err(ErrProfileRequired);
    const profile = newProfileName(input.profile.trim());
    if (!profile.ok) return err(profile.error);
    const pauseId = this.optional(input.pauseId, newPauseId);
    if (!pauseId.ok) return err(pauseId.error);

    const traceId = input.requestId !== undefined && input.requestId.length > 0 ? input.requestId : this.ids.newId();
    const token = input.token !== undefined && input.token.length > 0 ? input.token : undefined;
    const shown: JsonObject = {
      user_id: input.userId,
      session_id: sessionId.value,
      message: message.value,
      speak_movements: input.speakMovements,
      client: 'web_ui',
      request_id: traceId,
      profile: profile.value,
      ...(input.inputs === undefined ? {} : { inputs: input.inputs }),
      ...(input.returnMode === undefined ? {} : { return: input.returnMode }),
      ...(pauseId.value === undefined ? {} : { pause_id: pauseId.value }),
    };
    const body: JsonObject = token === undefined ? shown : { ...shown, token };

    const started = this.clock.nowMilliseconds();
    const answer = await this.gateway.sendMessage(body);
    const elapsedMs = Math.round(this.clock.nowMilliseconds() - started);
    if (!answer.ok) {
      this.logger.warn('message.send_failed', { code: answer.error.code });
      return err(joinErrors(ErrSendMessageFailed, answer.error));
    }
    const data = dataOf(answer.value.envelope);
    this.logger.info('message.sent', { elapsedMs, httpStatus: answer.value.httpStatus });
    return ok({
      traceId,
      request: shown,
      httpStatus: answer.value.httpStatus,
      envelope: answer.value.envelope as JsonValue,
      elapsedMs,
      success: flagOf(data, 'success') === true,
      response: textOf(data, 'response') ?? '',
      awaitingUserInput: flagOf(data, 'awaiting_user_input') === true,
      pauseId: textOf(data, 'pause_id'),
    });
  }

  /** optional checks a field that may be left blank: blank means not sent. */
  private optional(raw: string | undefined, check: (text: string) => Result<string, AppError>): Result<string | undefined, AppError> {
    if (raw === undefined || raw.trim().length === 0) return ok(undefined);
    return check(raw.trim());
  }
}
