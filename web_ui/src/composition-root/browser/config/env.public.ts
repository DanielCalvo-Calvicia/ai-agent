// =============================================================================
// PUBLIC ENVIRONMENT
// =============================================================================
// The only values the browser composition root reads. Everything here is public by
// construction (NEXT_PUBLIC_ values are compiled into the bundle): never a secret and
// never the location of the service. Both are server-only settings.

/** PublicEnv is the non-secret configuration of the browser. */
export interface PublicEnv {
  /** apiBaseUrl is prepended to the API paths; empty means the same origin as the page. */
  readonly apiBaseUrl: string;
}

/** readPublicEnv reads the public configuration. */
export function readPublicEnv(): PublicEnv {
  return { apiBaseUrl: (process.env.NEXT_PUBLIC_API_BASE_URL ?? '').replace(/\/+$/, '') };
}
