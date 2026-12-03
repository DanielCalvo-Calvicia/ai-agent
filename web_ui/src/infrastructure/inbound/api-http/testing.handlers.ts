import type { EndSessionPort, SendMessagePort, StartSessionPort } from '@/application/public/testing';
import type { HandlerOptions, RouteHandler } from './helpers/handler-options';
import { createEndSessionHandler, END_SESSION_ROUTE } from './routes/end-session';
import { createSendMessageHandler, SEND_MESSAGE_ROUTE } from './routes/send-message';
import { createStartSessionHandler, START_SESSION_ROUTE } from './routes/start-session';

// =============================================================================
// TESTING HANDLERS: which routes exist
// =============================================================================

/** TESTING_ROUTES is the complete list of the routes of the Testing menu. */
export const TESTING_ROUTES = { startSession: START_SESSION_ROUTE, sendMessage: SEND_MESSAGE_ROUTE, endSession: END_SESSION_ROUTE } as const;

/** TestingRouteName names one of them. */
export type TestingRouteName = keyof typeof TESTING_ROUTES;

/** TestingPorts are the inbound ports the handlers call. */
export interface TestingPorts {
  readonly startSession: StartSessionPort;
  readonly sendMessage: SendMessagePort;
  readonly endSession: EndSessionPort;
}

/** createTestingHandlers builds one Web-standard handler per route. */
export function createTestingHandlers(ports: TestingPorts, options: HandlerOptions): Record<TestingRouteName, RouteHandler> {
  return {
    startSession: createStartSessionHandler(ports.startSession, options),
    sendMessage: createSendMessageHandler(ports.sendMessage, options),
    endSession: createEndSessionHandler(ports.endSession, options),
  };
}
