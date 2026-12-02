// =============================================================================
// LAUNCHER
// =============================================================================
// `npm run dev` starts Next.js on WEB_UI_HOST:WEB_UI_PORT (defaults 127.0.0.1:9003).
// `npm run start` (this script with the argument `start`) serves a build the same way.

import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { readLaunchSettings } from './launch-settings.mjs';

const mode = process.argv[2] === 'start' ? 'start' : 'dev';

try {
  process.loadEnvFile('.env');
} catch {
  // no .env file: the process environment is the only source
}

let settings;
try {
  settings = readLaunchSettings(process.env);
} catch (error) {
  console.error(error.message);
  process.exit(1);
}

const require = createRequire(import.meta.url);
const nextBin = require.resolve('next/dist/bin/next');
const nextArguments = [nextBin, mode, '-H', settings.host, '-p', String(settings.port)];
if (mode === 'dev') nextArguments.push('--turbopack');

console.log(`web_ui (${mode}) on http://${settings.host}:${settings.port}`);
const child = spawn(process.execPath, nextArguments, { stdio: 'inherit' });
child.on('exit', (code) => process.exit(code ?? 0));
