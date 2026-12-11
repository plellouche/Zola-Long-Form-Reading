import type { MetadataRoute } from 'next';

/*
 * robots.txt — keeps crawler traffic from burning Vercel function time.
 *
 * Every page here is server-rendered on request (the layout reads the session
 * cookie), so each crawler hit costs a full render plus several API calls.
 * Before this file existed, ~99% of renders came from bots (mostly GPTBot
 * walking all ~47k article pages), which is what kept hitting the Hobby
 * plan's Active CPU limit.
 *
 * - Search engines (Google, Bing, DuckDuckGo, …) stay allowed on public pages
 *   so people can still find articles via search.
 * - AI-training and SEO-audit crawlers are disallowed entirely. They bring no
 *   readers. (Bulk AI crawlers are also denied by the Vercel Firewall "AI
 *   Bots → AI Crawlers" rule, which catches ones that ignore robots.txt.)
 * - Pages that are per-user, behind login, or endless (search results) are
 *   disallowed for everyone; they have no value in a search index.
 *
 * None of this affects human visitors: browsers don't read robots.txt.
 */

const BLOCKED_BOTS = [
  // AI training / dataset crawlers
  'GPTBot',
  'ClaudeBot',
  'anthropic-ai',
  'CCBot',
  'Google-Extended', // opts out of Gemini training only; Google Search unaffected
  'Applebot-Extended', // same for Apple Intelligence; Applebot search unaffected
  'Bytespider',
  'meta-externalagent',
  'Amazonbot',
  'PerplexityBot',
  'AzureAI-SearchBot',
  'cohere-ai',
  'Diffbot',
  'omgili',
  'Timpibot',
  // SEO-audit crawlers
  'AhrefsBot',
  'SemrushBot',
  'MJ12bot',
  'DotBot',
  'PetalBot',
  'DataForSeoBot',
  'BLEXBot',
];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: BLOCKED_BOTS, disallow: '/' },
      {
        userAgent: '*',
        allow: '/',
        disallow: [
          '/api/',
          '/auth/',
          '/admin/',
          '/dev/',
          '/settings',
          '/onboarding',
          '/discover',
          '/lists',
          '/search',
          '/login',
          '/signup',
          '/forgot-password',
          '/u/*/followers',
          '/u/*/following',
        ],
      },
    ],
  };
}
