import { NextResponse, type NextRequest } from 'next/server';
import { updateSession } from '@/lib/supabase/middleware';

export async function middleware(request: NextRequest) {
  // Supabase's password-reset emails land users at `<site_url>/?code=<uuid>`
  // because resetPasswordForEmail's redirectTo is sometimes silently ignored.
  // Catch the `?code=` query param at the root and forward to /auth/callback,
  // which exchanges the PKCE code for a session and then routes the user to
  // /auth/reset-password where they set a new password.
  const url = request.nextUrl;
  if (url.pathname === '/' && url.searchParams.has('code')) {
    const dest = url.clone();
    dest.pathname = '/auth/callback';
    dest.searchParams.set('next', '/auth/reset-password');
    return NextResponse.redirect(dest);
  }
  return await updateSession(request);
}

/*
 * The middleware only does useful work in two cases:
 *   1. `/?code=` password-reset links (redirect above).
 *   2. Requests carrying a Supabase session cookie, whose tokens may need
 *      refreshing (updateSession).
 * For everything else (anonymous visitors, search engines, AI crawlers) there
 * is no session to refresh, so running it only bills a Vercel invocation.
 * The `has` conditions below make Vercel skip the middleware entirely for
 * those requests. Behavior for signed-in users is unchanged.
 *
 * Cookie name: @supabase/ssr stores the session as
 * `sb-<project-ref>-auth-token`, split into `.0`, `.1`, … chunks when large.
 * The project ref comes from NEXT_PUBLIC_SUPABASE_URL. Next requires matcher
 * values to be literals (no variables), so it's spelled out below:
 * UPDATE BOTH COOKIE KEYS IF THE SUPABASE PROJECT CHANGES, or signed-in
 * sessions will stop being refreshed.
 *
 * `source` for the cookie entries = every path except static assets and
 * image files (same exclusions as before).
 */
export const config = {
  matcher: [
    { source: '/', has: [{ type: 'query', key: 'code' }] },
    {
      source: '/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
      has: [{ type: 'cookie', key: 'sb-rkyephzcumidqnhqmhfw-auth-token' }],
    },
    {
      source: '/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
      has: [{ type: 'cookie', key: 'sb-rkyephzcumidqnhqmhfw-auth-token.0' }],
    },
  ],
};
