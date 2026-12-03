// =============================================================================
// Start Session
// =============================================================================

/** StartSessionInboundDTO is what the page gives to start a session. */
export interface StartSessionInboundDTO {
  /** userId is the `user_id` every request carries: 3 to 128 characters. */
  readonly userId: string;
  readonly username: string;
  readonly email?: string;
  readonly sessionName?: string;
}
