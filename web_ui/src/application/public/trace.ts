// =============================================================================
// TRACE MODULE PUBLIC SURFACE
// =============================================================================
// The only path other modules, adapters, the composition roots and entry points may import from.
// The events of a message and the tree built from them: list, read, follow live, forget.

// Domain
export { ErrEventSeqInvalid, ErrNodePathInvalid, ErrTraceEventInvalid, ErrTraceIdInvalid } from '../../domain/trace/errors';
export type { TraceEventType, TraceNodeKind, TraceNodeStatus } from '../../domain/trace/rules';
export { type TraceEvent, newTraceEvent } from '../../domain/trace/entities/trace-event';
export type { TraceNode } from '../../domain/trace/entities/trace-node';
export type { TraceTree } from '../../domain/trace/entities/trace-tree';
export { type TraceId, newTraceId } from '../../domain/trace/value-objects/trace-id';
export { type EventSeq, newEventSeq } from '../../domain/trace/value-objects/event-seq';
export { type NodePath, newNodePath, nodeSegments } from '../../domain/trace/value-objects/node-path';
export { buildTraceTree } from '../../domain/trace/operations/build-trace-tree';
export { findStoppedNode } from '../../domain/trace/operations/find-stopped-node';
export { type StepInputLink, linkStepInputs } from '../../domain/trace/operations/link-step-inputs';

// Application: errors
export {
  ErrListTracesFailed,
  ErrReadTraceFailed,
  ErrForgetTracesFailed,
  ErrFollowTraceFailed,
} from '../errors/trace';

// Application: DTOs
export type { ForgetTracesInboundDTO } from '../dtos/trace/forget-traces.inbound';
export type { ReadTraceInboundDTO } from '../dtos/trace/read-trace.inbound';
export type { TraceListInboundDTO } from '../dtos/trace/trace-list.inbound';
export type { FollowTraceStateOutboundDTO } from '../dtos/trace/follow-trace-state.outbound';
export type { ForgetTracesOutboundDTO } from '../dtos/trace/forget-traces.outbound';
export type { ReadTraceOutboundDTO } from '../dtos/trace/read-trace.outbound';
export type { TraceEventOutboundDTO } from '../dtos/trace/trace-event.outbound';
export type { TraceEventsOutboundDTO } from '../dtos/trace/trace-events.outbound';
export type { TraceListOutboundDTO } from '../dtos/trace/trace-list.outbound';
export type { TraceStreamListenerOutboundDTO } from '../dtos/trace/trace-stream-listener.outbound';

// Application: ports
export type { FollowTracePort } from '../ports/inbound/trace/follow-trace.port';
export type { ForgetTracesPort } from '../ports/inbound/trace/forget-traces.port';
export type { ListTracesPort } from '../ports/inbound/trace/list-traces.port';
export type { ReadTracePort } from '../ports/inbound/trace/read-trace.port';
export type { TraceGatewayPort } from '../ports/outbound/trace/trace-gateway.port';
export type { TraceStreamPort } from '../ports/outbound/trace/trace-stream.port';

// Application: services (the composition roots build them)
export { FollowTraceService } from '../services/trace/follow-trace.service';
export { ForgetTracesService } from '../services/trace/forget-traces.service';
export { ListTracesService } from '../services/trace/list-traces.service';
export { ReadTraceService } from '../services/trace/read-trace.service';
