// =============================================================================
// CONTENT SECURITY POLICY
// =============================================================================
// The policy of every page. It is built per request by src/proxy.ts because the scripts of a page are
// allowed by a nonce that must be new for each response. It has no imports so the proxy can use it.

/** ContentSecurityPolicyOptions say what one response needs. */
export interface ContentSecurityPolicyOptions {
  /** nonce is a fresh, unpredictable value for this response; Next.js puts it on the scripts it renders. */
  readonly nonce: string;
  /** development allows `eval`, which React uses in development to rebuild server stacks in the browser. */
  readonly development: boolean;
}

/**
 * buildContentSecurityPolicy returns the header value. Scripts run only with the nonce (and the scripts
 * they load, `strict-dynamic`); there is no `'unsafe-inline'` for scripts. Styles still allow
 * `'unsafe-inline'`: the component library sets inline style attributes in server-rendered HTML, which
 * a style nonce would block. Everything else is closed: no plugins, no framing, no foreign origins; the
 * browser only talks to its own origin (the API), so `connect-src` is 'self'.
 */
export function buildContentSecurityPolicy({ nonce, development }: ContentSecurityPolicyOptions): string {
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${development ? " 'unsafe-eval'" : ''}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    ...(development ? [] : ['upgrade-insecure-requests']),
  ].join('; ');
}

/** API_CONTENT_SECURITY_POLICY is the policy of the JSON API: a response there is never a document. */
export const API_CONTENT_SECURITY_POLICY = "default-src 'none'; frame-ancestors 'none'";
