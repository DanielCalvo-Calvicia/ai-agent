import type { Metadata } from 'next';
import { connection } from 'next/server';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Agent developer page',
  description: 'See the configuration of the AI Agent service and follow every message through its steps. Local use only.',
};

export default async function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  // Every page is rendered per request: the Content-Security-Policy of src/proxy.ts carries a nonce that is
  // new for each response, and Next.js can only put it on the scripts of a page that is not prerendered.
  await connection();
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="font-body antialiased">{children}</body>
    </html>
  );
}
