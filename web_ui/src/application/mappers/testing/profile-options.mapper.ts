// =============================================================================
// PROFILE OPTIONS MAPPER
// =============================================================================

/** ProfileOption is one profile the Testing page offers: its name and the development token its file holds ('' when it has none). */
export interface ProfileOption {
  readonly name: string;
  readonly token: string;
}

type Json = unknown;

function record(value: Json): Readonly<Record<string, Json>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value) ? (value as Readonly<Record<string, Json>>) : {};
}

/**
 * profileOptionsOf reads the `profiles` view of the Dashboard into the profiles a message can ask: the ones that are enabled,
 * by name, each with the `token` its file holds. `default` is left out (the page offers it as "no profile"). Anything that is
 * not in the expected shape is skipped, so a view the page does not understand gives an empty list, never a failure.
 */
export function profileOptionsOf(content: Json): readonly ProfileOption[] {
  if (!Array.isArray(content)) return [];
  const options: ProfileOption[] = [];
  for (const entry of content) {
    const profile = record(entry);
    if (profile.enabled !== true || typeof profile.name !== 'string' || profile.name === 'default') continue;
    const token = record(profile.declaration).token;
    options.push({ name: profile.name, token: typeof token === 'string' ? token : '' });
  }
  return options.sort((first, second) => first.name.localeCompare(second.name));
}
