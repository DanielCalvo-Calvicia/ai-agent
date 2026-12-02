import { describe, expect, it } from 'vitest';
import { readLaunchSettings } from '../../scripts/launch-settings.mjs';

describe('readLaunchSettings', () => {
  it('uses 127.0.0.1:9003 when nothing is set', () => {
    expect(readLaunchSettings({})).toEqual({ host: '127.0.0.1', port: 9003 });
  });

  it('reads WEB_UI_HOST and WEB_UI_PORT', () => {
    expect(readLaunchSettings({ WEB_UI_HOST: 'localhost', WEB_UI_PORT: '9100' })).toEqual({ host: 'localhost', port: 9100 });
    expect(readLaunchSettings({ WEB_UI_HOST: '::1' }).host).toBe('::1');
    expect(readLaunchSettings({ WEB_UI_HOST: 'ui.localhost' }).host).toBe('ui.localhost');
  });

  it.each(['0.0.0.0', '192.168.1.20', 'example.com', 'localhost.evil.com'])('refuses the host %s', (host) => {
    expect(() => readLaunchSettings({ WEB_UI_HOST: host })).toThrow('WEB_UI_HOST');
  });

  it.each(['abc', '0', '70000', '90.5', '-1'])('refuses the port %s', (port) => {
    expect(() => readLaunchSettings({ WEB_UI_PORT: port })).toThrow('WEB_UI_PORT');
  });
});
