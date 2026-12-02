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

/** definitionFile returns the file under `resources/` the service writes a definition to: `profiles/<name>.json` and so on; a prompt is its own path. */
export function definitionFile(kind: string, name: string): string {
  if (kind === 'prompt') return name;
  const folder = FOLDERS[kind];
  return folder === undefined ? name : `${folder}/${name}.json`;
}
