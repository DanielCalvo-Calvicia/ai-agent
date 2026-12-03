/**
 * Import boundaries of the frontend hexagonal standard
 * (docs/architecture/architecture.md).
 * Layer-first layout: src/{domain,application,infrastructure,composition-root}, src/contracts for the wire
 * contract, src/app and src/proxy.ts for the framework entry points.
 * Every rule has a fixture that triggers it in tests/guards/depcruise.test.ts.
 * SEVERITY is 'error': the checks are required (T-13.8).
 */
const SEVERITY = 'error';

const AREAS = '(trace|testing|dashboard|definitions)';
// The folders of the application layer that are split by area (one subfolder or one file per area).
const AREA_FOLDERS = '(?:dtos|mappers|services|errors|ports/(?:inbound|outbound))';

/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      // Type-only imports are NOT exempt: a type from React would still tie the domain to a framework.
      name: 'domain-imports-only-domain',
      comment: 'The domain may import only the domain (node_modules, Node built-ins, application, contracts and infrastructure are forbidden).',
      severity: SEVERITY,
      from: { path: '^src/domain/' },
      to: { pathNot: '^src/domain/' },
    },
    {
      name: 'domain-areas-are-independent',
      comment: 'A domain area (trace, testing, dashboard, definitions) never imports another area; shared primitives live in domain/base.',
      severity: SEVERITY,
      from: { path: '^src/domain/([^/]+)/' },
      to: { path: `^src/domain/${AREAS}/`, pathNot: '^src/domain/$1/' },
    },
    {
      name: 'application-imports-only-domain-and-application',
      comment: 'The application layer imports only the domain and itself: no libraries, no contracts, no infrastructure.',
      severity: SEVERITY,
      from: { path: '^src/application/' },
      to: { pathNot: '^src/(domain|application)/' },
    },
    {
      name: 'application-areas-talk-through-public',
      comment: 'An application area reaches another area only through application/public/<area>.ts.',
      severity: SEVERITY,
      from: { path: `^src/application/${AREA_FOLDERS}/([^/.]+)` },
      to: { path: `^src/application/${AREA_FOLDERS}/${AREAS}`, pathNot: `^src/application/${AREA_FOLDERS}/$1` },
    },
    {
      name: 'application-uses-own-domain-area',
      comment: 'An application area imports the domain of its own area, and domain/base; another area only through its public barrel.',
      severity: SEVERITY,
      from: { path: `^src/application/${AREA_FOLDERS}/([^/.]+)` },
      to: { path: `^src/domain/${AREAS}/`, pathNot: '^src/domain/$1/' },
    },
    {
      name: 'contracts-are-leaf',
      comment: 'contracts depends on a schema library only.',
      severity: SEVERITY,
      from: { path: '^src/contracts/' },
      to: { path: '^src/(domain|application|infrastructure|composition-root|app/|proxy)' },
    },
    {
      name: 'adapters-do-not-import-each-other',
      comment: 'An inbound adapter folder never imports another inbound adapter folder (ui-react may use its own shared/design-system-*).',
      severity: SEVERITY,
      from: { path: '^src/infrastructure/inbound/([^/]+)/' },
      to: {
        path: '^src/infrastructure/inbound/[^/]+/',
        pathNot: ['^src/infrastructure/inbound/$1/', '^src/infrastructure/inbound/ui-react/shared/design-system-'],
      },
    },
    {
      // Outbound layout: outbound/<area>/<port>/<adapter>.adapter.ts, with <area>/helpers and <area>/errors beside the ports
      // and outbound/_shared for what several areas use. Areas depend on _shared, never the other way round.
      name: 'outbound-adapters-do-not-import-each-other',
      comment:
        'An outbound port folder (outbound/<area>/<port>) imports only itself, the helpers and errors of its own area, and outbound/_shared; ' +
        '_shared never imports an area.',
      severity: SEVERITY,
      from: { path: '^src/infrastructure/outbound/([^/]+)/([^/]+)/' },
      to: {
        path: '^src/infrastructure/outbound/[^/]+/[^/]+/',
        pathNot: [
          '^src/infrastructure/outbound/$1/$2/',
          '^src/infrastructure/outbound/_shared/',
          '^src/infrastructure/outbound/$1/(helpers|errors)/',
        ],
      },
    },
    {
      name: 'ui-never-imports-outbound',
      comment: 'UI adapters never import outbound adapters; they receive controllers from the composition root.',
      severity: SEVERITY,
      from: { path: '^src/infrastructure/inbound/ui-' },
      to: { path: '^src/infrastructure/outbound/' },
    },
    {
      name: 'app-imports-no-outbound',
      comment: 'Framework entry points import the composition root and inbound adapters, never outbound adapters.',
      severity: SEVERITY,
      from: { path: '^src/(app/|proxy\\.ts)' },
      to: { path: '^src/infrastructure/outbound/' },
    },
    {
      name: 'only-composition-root-imports-infrastructure',
      comment: 'Adapters are imported only by the composition root, other adapters (see the rules above) and entry points.',
      severity: SEVERITY,
      from: { pathNot: '^src/(composition-root|infrastructure|app/|proxy\\.ts)' },
      to: { path: '^src/infrastructure/' },
    },
    {
      name: 'outside-uses-public-barrels',
      comment:
        'Adapters, the composition root and entry points reach the domain and the application only through application/public/<area>.ts (domain/base primitives are allowed).',
      severity: SEVERITY,
      from: { path: '^src/(infrastructure|composition-root|app/|proxy\\.ts)' },
      to: { path: '^src/(domain|application)/', pathNot: ['^src/application/public/', '^src/domain/base/'] },
    },
    {
      name: 'no-circular',
      comment: 'No import cycles.',
      severity: SEVERITY,
      from: {},
      to: { circular: true },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    // node_modules must stay in the graph (only followed, not excluded) or imports of
    // libraries from the domain would be invisible to domain-imports-only-domain.
    exclude: { path: '(^|/)\\.next/' },
    tsConfig: { fileName: 'tsconfig.json' },
    tsPreCompilationDeps: true,
    enhancedResolveOptions: {
      exportsFields: ['exports'],
      conditionNames: ['import', 'require', 'node', 'default', 'types'],
      mainFields: ['module', 'main', 'types'],
    },
    reporterOptions: { text: { highlightFocused: true } },
  },
};
