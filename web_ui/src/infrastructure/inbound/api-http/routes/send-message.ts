import type { JsonObject } from '@/domain/base/json-value';
import { SEND_MESSAGE_PATH, sendMessageRequestSchema } from '@/contracts/api/v1/sessions/sessions.contract';
import type { SendMessagePort } from '@/application/public/testing';
import { defineRoute, fromBody } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';

// =============================================================================
// SEND MESSAGE ROUTE
// =============================================================================

const parseBody = fromBody(sendMessageRequestSchema);

/** SEND_MESSAGE_ROUTE declares where the send-message handler is served. */
export const SEND_MESSAGE_ROUTE = { method: 'POST', path: SEND_MESSAGE_PATH } as const;

/** createSendMessageHandler sends one message through `POST /session/message` and returns the envelope untouched with the time it took. */
export function createSendMessageHandler(sendMessage: SendMessagePort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'send-message',
      method: 'POST',
      parse: parseBody,
      run: (input) => sendMessage.execute({ ...input, inputs: input.inputs as JsonObject | undefined }),
      toBody: (value) => value,
    },
    options,
  );
}
