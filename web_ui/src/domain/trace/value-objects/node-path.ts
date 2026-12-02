import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { NODE_SEPARATOR } from '../rules';

// =============================================================================
// NodePath
// =============================================================================

/** NodePath is the place of an event in the tree: segments joined by `/`, for example `triage/1` or `triage/1/model/2`. */
export type NodePath = Brand<string, 'NodePath'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrNodePathInvalid = domain.ErrNodePathInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newNodePath returns a NodePath, or ErrNodePathInvalid. */
export function newNodePath(raw: string): Result<NodePath, AppError> {
  const failure = validateNodePath(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as NodePath);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateNodePath returns ErrNodePathInvalid when the value is empty or one of its segments is empty or blank. */
export function validateNodePath(value: string): AppError | undefined {
  if (value.length === 0) return ErrNodePathInvalid;
  for (const segment of value.split(NODE_SEPARATOR)) {
    if (segment.trim().length === 0) return ErrNodePathInvalid;
  }
  return undefined;
}

// -----------------------------------------------------------------------------
// OPERATIONS
// -----------------------------------------------------------------------------

/** nodeSegments returns the segments of a path. */
export function nodeSegments(path: NodePath): readonly string[] {
  return path.split(NODE_SEPARATOR);
}
