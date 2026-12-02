import { CHAIN_ORDER } from '../rules';

// =============================================================================
// ORDER CHAIN
// =============================================================================

/** ChainEntry names one definition of a chain of tagged copies: `<kind>/<name>`, as the service lists a dependent. */
export interface ChainEntry {
  readonly kind: string;
  readonly name: string;
}

/**
 * orderChain returns the definitions in the order their tagged copies must be created: what is used first
 * (a prompt, then a step, then a flow, then a profile). Entries of a kind that is not in the chain are left out,
 * and an entry listed twice is kept once. Within a kind the order of the input is kept.
 */
export function orderChain(entries: readonly ChainEntry[]): readonly ChainEntry[] {
  const seen = new Set<string>();
  const ordered: ChainEntry[] = [];
  for (const kind of CHAIN_ORDER) {
    for (const entry of entries) {
      const key = `${entry.kind}/${entry.name}`;
      if (entry.kind !== kind || seen.has(key)) continue;
      seen.add(key);
      ordered.push(entry);
    }
  }
  return ordered;
}
