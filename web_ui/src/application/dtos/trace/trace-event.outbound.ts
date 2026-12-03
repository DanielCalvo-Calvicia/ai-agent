// =============================================================================
// Trace Event
// =============================================================================

/** TraceEventOutboundDTO is one event as the service sent it, before the domain checks it. */
export interface TraceEventOutboundDTO {
  readonly traceId: string;
  readonly seq: number;
  readonly tMs: number;
  readonly type: string;
  readonly step: string;
  readonly attempt: number;
  readonly node: string;
  readonly data: Readonly<Record<string, unknown>>;
}
