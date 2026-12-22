// #############################################################################
// DEFINITIONS RULES
// #############################################################################

// =============================================================================
// Tag
// =============================================================================
/** TAG_PATTERN is the tag of a new version: `v<major>-<minor>`. A dot is not allowed in a definition name, so the tag has a hyphen. */
export const TAG_PATTERN = /^v(0|[1-9][0-9]{0,3})-(0|[1-9][0-9]{0,3})$/;

/** TAG_SUFFIX_PATTERN finds the tag at the end of a name made by the page: `<name>_<tag>`. */
export const TAG_SUFFIX_PATTERN = /^(.+)_(v(?:0|[1-9][0-9]{0,3})-(?:0|[1-9][0-9]{0,3}))$/;

/**
 * PROFILE_TAG_SUFFIX_PATTERN finds the tag at the end of a PROFILE name made by the page: `<name>_v<major>_<minor>`. A profile name is
 * public as `<pack>-<profile>` and `-` is the separator, so a profile name has only letters, digits and `_` (ADR-025): the hyphen of the tag becomes `_`.
 */
export const PROFILE_TAG_SUFFIX_PATTERN = /^(.+)_(v(?:0|[1-9][0-9]{0,3})_(?:0|[1-9][0-9]{0,3}))$/;

// =============================================================================
// DefinitionKind
// =============================================================================
/** DEFINITION_KINDS are the eight kinds of definition of the service (the admin routes' `kind`). */
export const DEFINITION_KINDS = ['profile', 'flow', 'step', 'model_set', 'mcp_server', 'prompt', 'state_fields', 'price_list'] as const;

/** DefinitionKindValue is one of DEFINITION_KINDS. */
export type DefinitionKindValue = (typeof DEFINITION_KINDS)[number];

/** EDITABLE_KINDS are the kinds that can have a tagged copy made from the page; `state_fields` and `price_list` are single catalogs the service loads by a fixed name, so they are read-only. */
export const EDITABLE_KINDS: readonly DefinitionKindValue[] = ['profile', 'flow', 'step', 'model_set', 'mcp_server', 'prompt'];

/** CHAIN_ORDER is the order tagged copies are created in, what is used first: a prompt, then a step, a flow, then a profile; a model set and an MCP server are used by the others and have no copy of their own made as a dependent. */
export const CHAIN_ORDER: readonly DefinitionKindValue[] = ['prompt', 'step', 'flow', 'profile'];

// =============================================================================
// DefinitionPack
// =============================================================================
/** DEFINITION_PACK_MAX_LENGTH is the longest pack name, in characters. */
export const DEFINITION_PACK_MAX_LENGTH = 64;

/** DEFINITION_PACK_PATTERN is what a pack name may contain: lower-case letters, digits and `_`; `-` is the separator of a public profile name (ADR-025). */
export const DEFINITION_PACK_PATTERN = /^[a-z0-9][a-z0-9_]*$/;

/** PROFILE_LOCAL_NAME_PATTERN is what the name of a profile inside its pack may contain: lower-case letters, digits and `_` (ADR-025). */
export const PROFILE_LOCAL_NAME_PATTERN = /^[a-z0-9][a-z0-9_]*$/;

// =============================================================================
// DefinitionName
// =============================================================================
/** DEFINITION_NAME_MAX_LENGTH is the longest definition name, in characters. */
export const DEFINITION_NAME_MAX_LENGTH = 128;

/** DEFINITION_NAME_PATTERN is what a name may contain: letters, digits, `_` and `-`; a prompt name is a path under `prompts/` and may also have `/` and `.`. */
export const DEFINITION_NAME_PATTERN = /^[A-Za-z0-9][A-Za-z0-9_-]*$/;

/** PROMPT_NAME_PATTERN is the path of a prompt file: letters, digits, `_`, `-`, `/` and `.`, with no `..`. */
export const PROMPT_NAME_PATTERN = /^[A-Za-z0-9][A-Za-z0-9_\-/.]*$/;
