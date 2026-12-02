// =============================================================================
// MASK VALUES
// =============================================================================

/** MASK is what a hidden value shows. */
export const MASK = '•••';

/**
 * maskValues returns a copy of a JSON value in which every text and every number is hidden, keys and structure kept.
 * It changes what the page shows, never what was sent or stored.
 */
export function maskValues(value: unknown): unknown {
  if (typeof value === 'string' || typeof value === 'number') return MASK;
  if (Array.isArray(value)) return value.map(maskValues);
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(Object.entries(value as Record<string, unknown>).map(([key, entry]) => [key, maskValues(entry)]));
  }
  return value;
}
