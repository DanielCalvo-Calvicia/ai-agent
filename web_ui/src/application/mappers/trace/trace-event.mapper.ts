import type { AppError } from '../../../domain/base/app-error';
import type { Result } from '../../../domain/base/result';
import { type TraceEvent, newTraceEvent } from '../../../domain/trace/entities/trace-event';
import type { TraceEventOutboundDTO } from '../../dtos/trace/trace-event.outbound';

// =============================================================================
// TRACE EVENT MAPPER
// =============================================================================

/** toTraceEvent turns an event as the service sent it into a domain event, or the error of the first part that is not valid. */
export function toTraceEvent(event: TraceEventOutboundDTO): Result<TraceEvent, AppError> {
  return newTraceEvent(event);
}
