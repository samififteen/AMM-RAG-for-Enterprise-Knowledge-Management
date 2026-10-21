/**
 * 09_frontend/09e — RE-CAPTURE of the evidence-panel screenshot.
 *
 * CMD (cwd frontend): node ../evidence/09_frontend/_09e_panel.js
 * DATE: see 09_screenshots_run.log (entry "09e re-run")
 *
 * Why this exists: the first run's selector `.card.cursor-pointer` matched
 * 0 assistant bubbles (the bubble class is `cursor-pointer rounded-2xl`, no
 * `card`), so the click never happened and 09e came out byte-identical to
 * 09d. The duplicate is kept in ../_quarantine/09e_chat_evidence_panel_DUPLICATE_OF_09d.png.
 *
 * This run produces a genuinely distinct frame, nothing mocked:
 *   1. log in, send the leave-policy question (withheld, low-confidence answer,
 *      panel auto-opens on it),
 *   2. send the MFA question (real llama3.1 answer, panel switches to it),
 *   3. CLICK BACK on the first answer bubble -> its "Why this answer?" panel
 *      re-opens (this is the interaction the file is named for),
 *   4. screenshot 09e_chat_evidence_panel.png.
 */
const path = require("path");
const { chromium } = require(path.join(__dirname, "..", "..", "frontend", "node_modules", "playwright-core"));

const EXEC = process.env.CHROME_PATH ||
  "C:\\Users\\habee\\AppData\\Local\\ms-playwright\\chromium-1217\\chrome-win64\\chrome.exe";
const BASE = "http://localhost:3000";
const OUT = __dirname;

const USER = { email: "evidence-ingest@example.com", pass: "EvidencePass1!" };

async function sendQuery(page, text) {
  await page.fill('textarea[placeholder*="Ask a question"]', text);
  const [resp] = await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/chat/query") && r.status() === 200,
      { timeout: 120000 }),
    page.click('button[type="submit"]:not([disabled])'),
  ]);
  await page.waitForTimeout(1500); // let the bubble + panel render
  return resp;
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXEC, headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();

  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.fill('input[type="email"]', USER.email);
  await page.fill('input[type="password"]', USER.pass);
  await Promise.all([
    page.waitForURL(/\/chat/, { timeout: 20000 }),
    page.click('button[type="submit"]'),
  ]);

  // (1) contradiction question -> withheld answer, panel auto-opens on it
  await sendQuery(page, "How many days of annual leave are employees entitled to?");
  console.log("q1 sent (withheld answer + auto panel)");

  // (2) MFA question -> real llama3.1 answer, panel switches to it
  await sendQuery(page, "What is required for remote access authentication?");
  console.log("q2 sent (real answer + panel switched)");

  // (3) click BACK on the FIRST answer -> its evidence panel re-opens.
  // The assistant bubble is `div.cursor-pointer.rounded-2xl` (no `.card`).
  const answers = page.locator("div.cursor-pointer.rounded-2xl");
  const n = await answers.count();
  console.log(`assistant bubbles found: ${n}`);
  if (n < 2) throw new Error(`expected 2 assistant bubbles, found ${n}`);
  await answers.first().click();
  await page.waitForTimeout(800);
  await answers.first().scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);

  // (4) screenshot
  await page.screenshot({ path: path.join(OUT, "09e_chat_evidence_panel.png") });
  console.log("09e_chat_evidence_panel.png");

  await browser.close();
  console.log("09e re-capture done");
})().catch((e) => { console.error("FAILED:", e.message); process.exit(1); });
