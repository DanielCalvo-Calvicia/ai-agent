// A fake of the service for the end-to-end journeys: a small HTTP server that answers with the recordings of the real
// service app (tests/contracts/recorded) and keeps definitions in memory. No model, no network, no real service.
// Started by config/playwright.config.ts on FAKE_AGENT_PORT (default 7997).

import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const recordedDir = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'contracts', 'recorded');
const token = process.env.FAKE_AGENT_TOKEN ?? 'e2e-admin-token';
const port = Number(process.env.FAKE_AGENT_PORT ?? '7997');

const recorded = (name) => JSON.parse(readFileSync(join(recordedDir, `${name}.json`), 'utf8'));
const streamText = readFileSync(join(recordedDir, 'trace-stream.txt'), 'utf8');
const recordedTraceId = '3f2b8c1e-0000-4000-8000-000000000001';
const NOT_THERE = { status: 404, json: { detail: 'Not Found' } };

const definitions = new Map([
  ['default/profile/chat', recorded('admin-read-profile').json.data.content],
  ['default/profile/default', { name: 'default', flow: 'special' }],
  ['default/flow/conversation', { name: 'conversation', steps: [{ step: 'draft_writer' }], result_from: 'draft_writer' }],
]);
const PACKS = ['default', 'dynamics', 'robot'];
const sessions = [];
const seen = [];

function send(response, answer) {
  response.writeHead(answer.status, { 'Content-Type': 'application/json' });
  response.end(JSON.stringify(answer.json));
}

function body(request) {
  return new Promise((resolve) => {
    let text = '';
    request.on('data', (chunk) => (text += chunk));
    request.on('end', () => resolve(text.length === 0 ? undefined : JSON.parse(text)));
  });
}

async function stream(response, traceId) {
  response.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store' });
  for (const block of streamText.split('\n\n').filter((entry) => entry.length > 0)) {
    response.write(`${block.replaceAll(recordedTraceId, traceId)}\n\n`);
    await new Promise((resolve) => setTimeout(resolve, 60));
  }
  response.end();
}

const server = createServer(async (request, response) => {
  const url = new URL(request.url, 'http://fake');
  const path = url.pathname;
  const data = await body(request);
  seen.push({ method: request.method, path, authorization: request.headers.authorization ?? null, body: data });

  if (path === '/__seen') return send(response, { status: 200, json: seen });
  if (path === '/health') return send(response, recorded('health'));
  if (path === '/session/start') {
    sessions.push(data);
    return send(response, recorded('session-start'));
  }
  if (path === '/session/message') {
    if (data?.profile === undefined || data.profile === '') return send(response, recorded('session-message-no-profile'));
    return send(response, recorded('session-message'));
  }
  if (path === '/session/end') return send(response, recorded('session-end'));
  if (path === '/openapi.json') return send(response, NOT_THERE);

  const internal = path.startsWith('/internal/') || path.startsWith('/admin/');
  if (!internal) return send(response, NOT_THERE);
  if (request.headers.authorization !== `Bearer ${token}`) return send(response, recorded('admin-wrong-token'));

  if (path === '/internal/dashboard/prompts/preview') return send(response, recorded('dashboard-prompt-preview'));
  if (path.startsWith('/internal/dashboard/')) {
    const parts = path.split('/').filter(Boolean);
    if (parts.length === 4) return send(response, recorded('dashboard-profile-entry'));
    try {
      return send(response, recorded(`dashboard-${parts[2]}`));
    } catch {
      return send(response, { status: 404, json: { status: 'error', data: null } });
    }
  }
  if (path === '/internal/traces') return send(response, recorded('traces-list'));
  if (path.startsWith('/internal/traces/')) {
    const parts = path.split('/').filter(Boolean);
    if (parts[3] === 'stream') return stream(response, parts[2]);
    return send(response, recorded('trace-events'));
  }

  const parts = path.split('/').filter(Boolean).slice(2).map(decodeURIComponent);
  const [pack, kind, ...rest] = parts;
  if (!PACKS.includes(pack)) return send(response, recorded('admin-pack-not-found'));
  if (rest.length === 0) {
    const names = [...definitions.keys()].filter((key) => key.startsWith(`${pack}/${kind}/`)).map((key) => key.slice(pack.length + kind.length + 2));
    const base = recorded('admin-list-profile');
    return send(response, { status: 200, json: { ...base.json, data: { ...base.json.data, names } } });
  }
  if (rest[rest.length - 1] === 'dependents') return send(response, recorded('admin-dependents'));
  const key = `${pack}/${kind}/${rest.join('/')}`;
  if (request.method === 'GET') {
    const content = definitions.get(key);
    if (content === undefined) return send(response, { status: 404, json: { status: 'error', data: { success: false } } });
    const base = recorded('admin-read-profile');
    return send(response, { status: 200, json: { ...base.json, data: { ...base.json.data, content } } });
  }
  if (request.method === 'PUT') {
    if (request.headers['if-none-match'] === '*' && definitions.has(key)) return send(response, recorded('admin-create-exists'));
    definitions.set(key, data.content);
    return send(response, recorded('admin-create'));
  }
  definitions.delete(key);
  return send(response, recorded('admin-remove'));
});

server.listen(port, '127.0.0.1', () => console.log(`fake agent on http://127.0.0.1:${port}`));
