import type {NextConfig} from 'next';
import { API_CONTENT_SECURITY_POLICY } from './src/composition-root/server/config/content-security-policy';

// The Content-Security-Policy of the pages is set per request by src/proxy.ts (it carries a nonce). The JSON API
// has a fixed policy below: a response there is never a document.
const securityHeaders = [
  {
    key: 'X-DNS-Prefetch-Control',
    value: 'on'
  },
  {
    key: 'X-Content-Type-Options',
    value: 'nosniff'
  },
  {
    key: 'X-Frame-Options',
    value: 'DENY'
  },
  {
    // Obsolete filter that can itself be abused; modern browsers rely on the CSP.
    key: 'X-XSS-Protection',
    value: '0'
  },
  {
    key: 'Referrer-Policy',
    value: 'strict-origin-when-cross-origin'
  },
  {
    key: 'Permissions-Policy',
    value: 'camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()'
  },
  {
    key: 'Cross-Origin-Opener-Policy',
    value: 'same-origin'
  }
];

const nextConfig: NextConfig = {
  /* config options here */
  // The framework version is not advertised in a response header.
  poweredByHeader: false,
  typescript: {
    // WARNING: Setting to true hides type errors that could indicate security issues
    ignoreBuildErrors: false,
  },
  // No remote image hosts: the application does not use next/image, so the image optimizer is not an open proxy.
  async headers() {
    return [
      {
        source: '/:path*',
        headers: securityHeaders,
      },
      {
        source: '/api/:path*',
        headers: [{ key: 'Content-Security-Policy', value: API_CONTENT_SECURITY_POLICY }],
      },
    ];
  },
};

export default nextConfig;
