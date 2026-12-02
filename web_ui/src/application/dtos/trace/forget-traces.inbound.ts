// =============================================================================
// Forget Traces
// =============================================================================

/** ForgetTracesInboundDTO says which trace to forget: one message, or all of them when there is no id. */
export interface ForgetTracesInboundDTO {
  readonly traceId?: string;
}
