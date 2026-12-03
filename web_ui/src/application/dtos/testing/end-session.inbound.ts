// =============================================================================
// End Session
// =============================================================================

/** EndSessionInboundDTO is what the page gives to end a session. */
export interface EndSessionInboundDTO {
  readonly userId: string;
  readonly sessionId: string;
}
