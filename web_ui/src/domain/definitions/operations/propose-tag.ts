
// =============================================================================
// PROPOSE TAG
// =============================================================================

function escaped(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * proposeTag proposes the tag for the next version of a definition: `v1-0` when there is none, otherwise the highest
 * `v<major>-<minor>` of the names already there with its minor plus one. The user can type another; it is only a proposal.
 */
export function proposeTag(kind: string, name: string, existingNames: readonly string[]): string {
  const dot = name.lastIndexOf('.');
  const hasExtension = kind === 'prompt' && dot > name.lastIndexOf('/');
  const stem = hasExtension ? name.slice(0, dot) : name;
  const extension = hasExtension ? name.slice(dot) : '';
  const pattern = new RegExp(`^${escaped(stem)}_v(\\d+)[-_](\\d+)${escaped(extension)}$`);
  let best: [number, number] | undefined;
  for (const existing of existingNames) {
    const found = pattern.exec(existing);
    if (found === null) continue;
    const major = Number(found[1]);
    const minor = Number(found[2]);
    if (best === undefined || major > best[0] || (major === best[0] && minor > best[1])) best = [major, minor];
  }
  return best === undefined ? 'v1-0' : `v${best[0]}-${best[1] + 1}`;
}
