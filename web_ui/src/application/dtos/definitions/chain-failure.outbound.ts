import type { AppError } from '../../../domain/base/app-error';

// =============================================================================
// Chain Failure
// =============================================================================

/** ChainFailureOutboundDTO is the cause of ErrChainRolledBack: which definition was refused, why, and what happened to the ones already created. */
export interface ChainFailureOutboundDTO {
  readonly refused: string;
  readonly refusal: AppError;
  readonly rolledBack: readonly string[];
  /** stuck are the definitions that could not be removed again: they are still there. */
  readonly stuck: readonly string[];
}
