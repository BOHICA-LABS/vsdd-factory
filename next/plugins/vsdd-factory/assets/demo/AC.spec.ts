/**
 * Playwright Demo Spec — vsdd-factory (one acceptance criterion).
 *
 * Placeholders, filled by the method when it copies this file:
 *   {url}      the address the product serves on (localhost with a port)
 *   {demo_dir} the directory of the demo evidence (a `.factory/demo/` path)
 *   {k}        the acceptance criterion number
 *
 * ONE test per acceptance criterion, ONE screenshot per test.
 */

import { test } from '@playwright/test';

// === Factory-standard config ===
// Video is off: the tape (AC.tape) carries the moving picture; this spec
// freezes the moment the acceptance criterion shows. The one screenshot a
// test is taken by the test's own page.screenshot call below, so the
// runner-wide screenshot setting stays off.
test.use({
  video: 'off',
  viewport: { width: 1280, height: 720 },
});

test('AC-{k}: the product serves the acceptance criterion', async ({ page }) => {
  // Navigate to the product under demonstration.
  await page.goto('{url}');

  // The single screenshot of this test: the moment the AC shows.
  await page.screenshot({
    path: '{demo_dir}/AC-{k}.png',
    fullPage: false,
  });
});
