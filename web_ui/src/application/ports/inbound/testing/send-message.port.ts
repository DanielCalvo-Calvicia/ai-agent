import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { SendMessageInboundDTO } from '../../../dtos/testing/send-message.inbound';
import type { SendMessageOutboundDTO } from '../../../dtos/testing/send-message.outbound';

// =============================================================================
// SEND MESSAGE PORT
// =============================================================================

/** SendMessagePort sends one message of a session through the public route, body as built by the page. */
export interface SendMessagePort {
  execute(input: SendMessageInboundDTO): Promise<Result<SendMessageOutboundDTO, AppError>>;
}
