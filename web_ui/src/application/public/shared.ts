// =============================================================================
// SHARED PUBLIC SURFACE
// =============================================================================
// What every area uses and the composition roots provide: the clock, the ids, the logger, the notifier and the errors a call to the service can come back with.

export {
  ErrAgentUnreachable,
  ErrSwitchOff,
  ErrUnauthorized,
  ErrAgentRejected,
  ErrAgentAnswerInvalid,
  ErrDefinitionExists,
  ErrPackNotFound,
  ErrPackReadOnly,
  ErrNotFound,
} from '../errors/shared';
export type { NoticeOutboundDTO } from '../dtos/shared/notice.outbound';
export type { ClockPort } from '../ports/outbound/shared/clock.port';
export type { IdGeneratorPort } from '../ports/outbound/shared/id-generator.port';
export type { LoggerPort } from '../ports/outbound/shared/logger.port';
export type { NotifierPort } from '../ports/outbound/shared/notifier.port';
