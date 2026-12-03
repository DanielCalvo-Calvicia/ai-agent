import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Send Message
// =============================================================================

/** SendMessageInboundDTO is what the page gives to send one message. Nothing here is added to the body except `client` and `request_id`. */
export interface SendMessageInboundDTO {
  readonly userId: string;
  readonly sessionId: string;
  readonly message: string;
  readonly speakMovements: boolean;
  readonly profile?: string;
  readonly token?: string;
  readonly inputs?: JsonValue;
  readonly returnMode?: 'text' | 'full';
  readonly pauseId?: string;
  /** requestId is the id the page already opened the live stream for; without it one is made. */
  readonly requestId?: string;
}
