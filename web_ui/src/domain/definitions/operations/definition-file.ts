// =============================================================================
// DEFINITION FILE
// =============================================================================

const FOLDERS: Readonly<Record<string, string>> = {
  profile: 'profiles',
  flow: 'flows',
  step: 'step_defs',
  model_set: 'model_sets',
  mcp_server: 'mcps',
};

/** definitionFile returns the file the service writes a definition to, relative to its folder: `packs/<pack>/profiles/<name>.json` and so on; a prompt is its own path inside the pack. A kind with no pack (`''`) is a file of `resources/config/`. */
export function definitionFile(pack: string, kind: string, name: string): string {
  const inPack = (path: string): string => (pack.length === 0 ? path : `packs/${pack}/${path}`);
  if (kind === 'prompt') return inPack(name);
  const folder = FOLDERS[kind];
  return folder === undefined ? inPack(name) : inPack(`${folder}/${name}.json`);
}
