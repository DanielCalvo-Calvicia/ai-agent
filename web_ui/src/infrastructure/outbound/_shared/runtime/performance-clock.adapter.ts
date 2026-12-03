import type { ClockPort } from '@/application/public/shared';

// =============================================================================
// PERFORMANCE CLOCK
// =============================================================================

/** PerformanceClock is a clock that never goes back (`performance.now`). */
export class PerformanceClock implements ClockPort {
  nowMilliseconds(): number {
    return performance.now();
  }
}
