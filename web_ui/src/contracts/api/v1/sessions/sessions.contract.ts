import '../zod-setup';
import { z } from 'zod';

// =============================================================================
// SESSIONS CONTRACT
// =============================================================================

/** The three routes of the Testing menu: the public routes of the service, called with the body the page built. */
export const START_SESSION_PATH = '/api/v1/sessions/start';
export const SEND_MESSAGE_PATH = '/api/v1/sessions/message';
export const END_SESSION_PATH = '/api/v1/sessions/end';

const userId = z.string().min(3).max(128);

/** startSessionRequestSchema is the body of POST START_SESSION_PATH. */
export const startSessionRequestSchema = z.strictObject({
  userId,
  username: z.string().min(1).max(200),
  email: z.string().max(320).optional(),
  sessionName: z.string().max(200).optional(),
});

/** startSessionResponseSchema is the session, the request that was sent and the envelope of the service untouched. */
export const startSessionResponseSchema = z.strictObject({
  sessionId: z.string(),
  userId: z.string(),
  request: z.record(z.string(), z.unknown()),
  httpStatus: z.number(),
  envelope: z.unknown(),
  elapsedMs: z.number(),
});

/** sendMessageRequestSchema is the body of POST SEND_MESSAGE_PATH: what the page built; nothing else is accepted. */
export const sendMessageRequestSchema = z.strictObject({
  userId,
  sessionId: z.string().min(1).max(128),
  message: z.string().min(1).max(10_000),
  speakMovements: z.boolean(),
  profile: z.string().max(64).optional(),
  token: z.string().max(500).optional(),
  inputs: z.record(z.string(), z.unknown()).optional(),
  returnMode: z.enum(['text', 'full']).optional(),
  pauseId: z.string().max(128).optional(),
  requestId: z.string().max(128).optional(),
});

/** sendMessageResponseSchema is the answer: the request as sent (no token), the envelope untouched and the time it took. */
export const sendMessageResponseSchema = z.strictObject({
  traceId: z.string(),
  request: z.record(z.string(), z.unknown()),
  httpStatus: z.number(),
  envelope: z.unknown(),
  elapsedMs: z.number(),
  success: z.boolean(),
  response: z.string(),
  awaitingUserInput: z.boolean(),
  pauseId: z.string().optional(),
});

/** endSessionRequestSchema is the body of POST END_SESSION_PATH. */
export const endSessionRequestSchema = z.strictObject({ userId, sessionId: z.string().min(1).max(128) });

/** endSessionResponseSchema is the answer to ending a session. */
export const endSessionResponseSchema = z.strictObject({ httpStatus: z.number(), envelope: z.unknown(), elapsedMs: z.number() });
