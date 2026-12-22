import type { Tag } from '../value-objects/tag';
import { PROFILE_TAG_SUFFIX_PATTERN, TAG_SUFFIX_PATTERN } from '../rules';

// =============================================================================
// TAGGED NAME
// =============================================================================

/**
 * taggedName returns the name of the new version of a definition: `<name>_<tag>`; for a prompt file the tag goes before the extension (`prompts/1_triage_v1-0.txt`).
 * A profile name has no `-` (it is the separator of `<pack>-<profile>`, ADR-025), so the tag of a profile is written with `_`: `chat_v1_0`.
 */
export function taggedName(kind: string, name: string, tag: Tag): string {
  if (kind === 'profile') return `${name}_${tag.replace('-', '_')}`;
  if (kind !== 'prompt') return `${name}_${tag}`;
  const dot = name.lastIndexOf('.');
  const slash = name.lastIndexOf('/');
  if (dot > slash) return `${name.slice(0, dot)}_${tag}${name.slice(dot)}`;
  return `${name}_${tag}`;
}

/** isTaggedName says whether a name ends in a tag the page makes (`_v<major>-<minor>`; for a profile `_v<major>_<minor>`): only such a version may be removed from the page. */
export function isTaggedName(kind: string, name: string): boolean {
  if (kind === 'profile') return PROFILE_TAG_SUFFIX_PATTERN.test(name);
  const withoutExtension = kind === 'prompt' && name.lastIndexOf('.') > name.lastIndexOf('/') ? name.slice(0, name.lastIndexOf('.')) : name;
  return TAG_SUFFIX_PATTERN.test(withoutExtension);
}
