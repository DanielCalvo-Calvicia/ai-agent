// =============================================================================
// TESTING MODULE PUBLIC SURFACE
// =============================================================================
// The only path other modules, adapters, the composition roots and entry points may import from.
// A session of the service and its messages, through the three public routes.

// Domain
export { ErrMessageTextInvalid, ErrPauseIdInvalid, ErrProfileNameInvalid, ErrSessionIdInvalid } from '../../domain/testing/errors';
export { type MessageText, newMessageText } from '../../domain/testing/value-objects/message-text';
export { type PauseId, newPauseId } from '../../domain/testing/value-objects/pause-id';
export { type ProfileName, newProfileName } from '../../domain/testing/value-objects/profile-name';
export { type SessionId, newSessionId } from '../../domain/testing/value-objects/session-id';

// Application: errors
export {
  ErrStartSessionFailed,
  ErrSendMessageFailed,
  ErrEndSessionFailed,
  ErrUserIdInvalid,
  ErrUsernameRequired,
  ErrInputsInvalid,
  ErrProfileRequired,
  ErrNoSession,
} from '../errors/testing';

// Application: DTOs
export type { EndSessionInboundDTO } from '../dtos/testing/end-session.inbound';
export type { SendMessageInboundDTO } from '../dtos/testing/send-message.inbound';
export type { StartSessionInboundDTO } from '../dtos/testing/start-session.inbound';
export type { AgentAnswerOutboundDTO } from '../dtos/testing/agent-answer.outbound';
export type { EndSessionOutboundDTO } from '../dtos/testing/end-session.outbound';
export type { SendMessageOutboundDTO } from '../dtos/testing/send-message.outbound';
export type { StartSessionOutboundDTO } from '../dtos/testing/start-session.outbound';
export type { TestingScreenStateOutboundDTO } from '../dtos/testing/testing-screen-state.outbound';

// Application: ports
export type { EndSessionPort } from '../ports/inbound/testing/end-session.port';
export type { SendMessagePort } from '../ports/inbound/testing/send-message.port';
export type { StartSessionPort } from '../ports/inbound/testing/start-session.port';
export type { TestingScreenPort } from '../ports/inbound/testing/testing-screen.port';
export type { AgentPublicGatewayPort } from '../ports/outbound/testing/agent-public-gateway.port';

// Application: services (the composition roots build them)
export { EndSessionService } from '../services/testing/end-session.service';
export { SendMessageService } from '../services/testing/send-message.service';
export { StartSessionService } from '../services/testing/start-session.service';
export { TestingScreenService } from '../services/testing/testing-screen.service';
