// =============================================================================
// Trace List
// =============================================================================

/** TraceListOutboundDTO is the list of the messages the service keeps, newest first. */
export interface TraceListOutboundDTO {
  readonly traces: readonly {
    readonly traceId: string;
    readonly sessionId: string;
    readonly profile: string;
    readonly startedAt: string;
    readonly status: string;
    readonly events: number;
  }[];
}
