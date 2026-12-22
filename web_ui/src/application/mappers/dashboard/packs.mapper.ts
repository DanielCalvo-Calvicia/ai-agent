// =============================================================================
// PACKS MAPPER
// =============================================================================

type Json = unknown;

function record(value: Json): Readonly<Record<string, Json>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value) ? (value as Readonly<Record<string, Json>>) : {};
}

/**
 * packsOf reads the `profiles` view of the Dashboard into the names of the packs the service runs, sorted and each once: every entry carries its `pack` (ADR-025).
 * A view in another shape gives an empty list, never a failure, so the page can fall back to a typed name.
 */
export function packsOf(content: Json): readonly string[] {
  if (!Array.isArray(content)) return [];
  const found = new Set<string>();
  for (const entry of content) {
    const pack = record(entry).pack;
    if (typeof pack === 'string' && pack.length > 0) found.add(pack);
  }
  return [...found].sort((first, second) => first.localeCompare(second));
}
