import type { Tag } from '../value-objects/tag';
import { TAG_SUFFIX_PATTERN } from '../rules';

// =============================================================================
// TAGGED NAME
// =============================================================================

/** taggedName returns the name of the new version of a definition: `<name>_<tag>`; for a prompt file the tag goes before the extension (`prompts/1_triage_v1-0.txt`). */
export function taggedName(kind: string, name: string, tag: Tag): string {
  if (kind !== 'prompt') return `${name}_${tag}`;
  const dot = name.lastIndexOf('.');
  const slash = name.lastIndexOf('/');
  if (dot > slash) return `${name.slice(0, dot)}_${tag}${name.slice(dot)}`;
  return `${name}_${tag}`;
}

/** isTaggedName says whether a name ends in a tag the page makes (`_v<major>-<minor>`): only such a version may be removed from the page. */
export function isTaggedName(kind: string, name: string): boolean {
  const withoutExtension = kind === 'prompt' && name.lastIndexOf('.') > name.lastIndexOf('/') ? name.slice(0, name.lastIndexOf('.')) : name;
  return TAG_SUFFIX_PATTERN.test(withoutExtension);
}
