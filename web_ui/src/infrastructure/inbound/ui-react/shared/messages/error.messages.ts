// =============================================================================
// ERROR MESSAGES
// =============================================================================
// The words for the code of a failure. The page chooses the text from the code: it never shows a message of the service.

const KNOWN: Readonly<Record<string, string>> = {
  AgentUnreachable: 'The service does not answer. Is it running, and is AI_AGENT_BASE_URL right?',
  AgentAnswerInvalid: 'The service answered in a shape this page does not know.',
  AgentRejected: 'The service refused the request.',
  Unauthorized: 'The service refused the admin token, or this project has none (AI_AGENT_ADMIN_TOKEN).',
  SwitchOff: 'The service does not offer this: its switch is off.',
  NotFound: 'There is no such thing.',
  DefinitionExists: 'A definition with that name already exists. Nothing was changed.',
  PackNotFound: 'There is no such pack in the service.',
  PackReadOnly: 'This pack is installed as a package: it can be read here, never written.',
  ProfileRequired: 'Choose a profile, written <pack>-<profile> (for example default-chat): the service refuses a message with none.',
  DefinitionPackInvalid: 'The pack is not valid: lower-case letters, digits and `_`.',
  InvalidRequest: 'The request is not valid.',
  ViewNameInvalid: 'That view does not exist.',
  PromptSelectionInvalid: 'Give a profile and a step: lower-case letters, digits, `_` and `-`.',
  KindReadOnly: 'This kind of definition is read-only here: the service loads it by a fixed name, so a copy would never be used.',
  NotTagged: 'Only a version made here (a name ending in _v<major>-<minor>) can be removed. An original never can.',
  TagInvalid: 'The tag must look like v1-0: v, a number, a hyphen and a number.',
  RemoveFailed: 'The service refused to remove it: something still uses it, or it is not there.',
  DefinitionKindInvalid: 'That kind of definition does not exist.',
  DefinitionNameInvalid: 'That name is not valid.',
  InternalError: 'Something went wrong in the page.',
};

/** errorText returns the words for the code of a failure; an unknown code is shown as it is, so nothing is hidden. */
export function errorText(code: string | undefined): string {
  if (code === undefined) return KNOWN.InternalError;
  return KNOWN[code] ?? `Failed: ${code}`;
}
