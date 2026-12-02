// =============================================================================
// PRODUCTION GUARD
// =============================================================================
// This project is for developer machines. Built for production it answers 404 to
// every request unless WEB_UI_ALLOW_PRODUCTION=1. It has no imports so the proxy can use it.

/** shouldAnswerNotFound says whether every route must answer 404 in this environment. */
export function shouldAnswerNotFound(environment: Readonly<Record<string, string | undefined>>): boolean {
  return environment.NODE_ENV === 'production' && environment.WEB_UI_ALLOW_PRODUCTION?.trim() !== '1';
}
