// =============================================================================
// Trace List
// =============================================================================

/** TraceListInboundDTO says which kept messages to list: all, or the ones of one session. */
export interface TraceListInboundDTO {
  readonly sessionId?: string;
}
