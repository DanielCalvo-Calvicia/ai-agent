import '../zod-setup';
import { z } from 'zod';

// =============================================================================
// DEFINITIONS CONTRACT
// =============================================================================

/** definitionsKindPath is the route that lists the names of a kind in a pack (GET) and creates a tagged version of one of its definitions (POST). */
export function definitionsKindPath(pack: string, kind: string): string {
  return `/api/v1/definitions/${encodeURIComponent(pack)}/${encodeURIComponent(kind)}`;
}

/** definitionPath is the route of one definition of a pack (GET: read it, DELETE: remove a tagged version). The name is URL-encoded: a prompt name has a `/`. */
export function definitionPath(pack: string, kind: string, name: string): string {
  return `${definitionsKindPath(pack, kind)}/${encodeURIComponent(name)}`;
}

/** dependentsPath is the route that lists what uses a definition inside its pack. */
export function dependentsPath(pack: string, kind: string, name: string): string {
  return `${definitionPath(pack, kind, name)}/dependents`;
}

/** definitionResponseSchema is a definition as the service stores it. */
export const definitionResponseSchema = z.strictObject({ pack: z.string(), kind: z.string(), name: z.string(), content: z.unknown() });

/** nameListResponseSchema is a list of names. */
export const nameListResponseSchema = z.strictObject({ names: z.array(z.string()) });

/** dependentsResponseSchema is what uses a definition inside its pack, as `<kind>/<name>`. */
export const dependentsResponseSchema = z.strictObject({ names: z.array(z.string()) });

/** createTaggedRequestSchema is the body of POST definitionsKindPath: which definition to copy, the tag typed by the user and whether to copy what uses it. */
export const createTaggedRequestSchema = z.strictObject({
  name: z.string().min(1).max(128),
  tag: z.string().max(32),
  withChain: z.boolean(),
  /** content is what the form edited of the definition itself; the service checks it as it checks any definition. */
  content: z.unknown().optional(),
});

/** createTaggedResponseSchema is every definition the chain created. */
export const createTaggedResponseSchema = z.strictObject({
  created: z.array(z.strictObject({ pack: z.string(), kind: z.string(), name: z.string(), file: z.string() })),
});

/** removedResponseSchema says a tagged version was removed. */
export const removedResponseSchema = z.strictObject({ pack: z.string(), kind: z.string(), name: z.string(), version: z.number() });
