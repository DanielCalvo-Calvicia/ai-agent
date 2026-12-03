import { z } from 'zod';

// =============================================================================
// ZOD SETUP
// =============================================================================
// Imported first by every contract file, so it runs before the first schema is created.
//
// By default zod builds a faster parser with `new Function(...)` and first probes whether the page may
// use `eval`. The Content-Security-Policy does not allow `eval` (no 'unsafe-eval' in production), so in the
// browser that probe is blocked: validation still works through zod's fallback, but every page load
// reports a policy violation. `jitless` makes zod skip the probe and always use the plain parser. For
// request bodies of a few fields the speed difference is not measurable.

z.config({ jitless: true });

export {};
