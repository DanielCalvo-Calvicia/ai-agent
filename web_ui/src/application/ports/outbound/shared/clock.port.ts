// =============================================================================
// CLOCK PORT
// =============================================================================

/** ClockPort gives time to the core, which may not read it itself. */
export interface ClockPort {
  /** nowMilliseconds is a clock that never goes back, in milliseconds: only the difference of two readings means anything. */
  nowMilliseconds(): number;
}
