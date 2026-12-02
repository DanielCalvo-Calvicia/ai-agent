// =============================================================================
// ENCODE NAME
// =============================================================================

/** encodeName encodes a definition name for a path of the service: each segment is encoded and the `/` of a prompt path stays. */
export function encodeName(name: string): string {
  return name.split('/').map(encodeURIComponent).join('/');
}
