/**
 * 09_frontend — real browser screenshots against the running app
 * (backend http://localhost:8000, frontend production build on http://localhost:3000).
 *
 * CMD (cwd frontend): node ../evidence/09_frontend/_09_screenshots.js
 *
 * Produces, with nothing mocked:
 *   09a_login.png                the login screen
 *   09b_register.png             the registration screen
 *   09c_documents.png            documents page (real ingested docs, status cards)
 *   09d_chat_withheld.png        AMM-RAG withholding a low-confidence answer (contradiction case)
 *   09e_chat_evidence_panel.png  the same answer selected -> "Why this answer?" panel w/ trace
 *   09f_chat_real_answer.png     a real llama3.1 answer with citations + confidence badge
 *   09g_admin.png                admin dashboard (logged in as a promoted ADMIN)
 */
const path = require("path");
// resolved explicitly: the script lives in evidence/, the package is installed
// (npm install --no-save) under frontend/node_modules
const { chromium } = require(path.join(__dirname, "..", "..", "frontend", "node_modules", "playwright-core"));

const EXEC = process.env.CHROME_PATH ||
  "C:\\Users\\habee\\AppData\\Local\\ms-playwright\\chromium-1217\\chrome-win64\\chrome.exe";
const BASE = "http://localhost:3000";
const OUT = __dirname;

const USER = { email: "evidence-ingest@example.com", pass: "EvidencePass1!" };
const ADMIN = { email: "evidence-admin@example.com", pass: "AdminPass1!" };

async function login(page, creds) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.fill('input[type="email"]', creds.email);
  await page.fill('input[type="password"]', creds.pass);
  await Promise.all([
    page.waitForURL(/\/chat/, { timeout: 20000 }),
    page.click('button[type="submit"]'),
  ]);
}

async function sendQuery(page, text) {
  await page.fill('textarea[placeholder*="Ask a question"]', text);
  const [resp] = await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/chat/query") && r.status() === 200,
      { timeout: 120000 }),
    page.click('button[type="submit"]:not([disabled])'),
  ]);
  await page.waitForTimeout(1200); // let the bubble render
  return resp;
}

(async () => {
  const browser = await chromium.launch({ executablePath: EXEC, headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();

  // a) login screen
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(OUT, "09a_login.png") });
  console.log("09a_login.png");

  // b) register screen
  await page.goto(`${BASE}/register`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(OUT, "09b_register.png") });
  console.log("09b_register.png");

  // log in as the evidence user
  await login(page, USER);

  // c) documents page — real ingested documents
  await page.goto(`${BASE}/documents`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(OUT, "09c_documents.png"), fullPage: true });
  console.log("09c_documents.png");

  // d) withheld answer on the contradictory leave question
  await page.goto(`${BASE}/chat`, { waitUntil: "networkidle" });
  await sendQuery(page, "How many days of annual leave are employees entitled to?");
  await page.screenshot({ path: path.join(OUT, "09d_chat_withheld.png") });
  console.log("09d_chat_withheld.png");

  // e) select the answer -> "Why this answer?" evidence panel (right column at lg+)
  const bubbles = page.locator(".card.cursor-pointer");
  const n = await bubbles.count();
  if (n > 0) {
    await bubbles.last().click();
    await page.waitForTimeout(800);
  }
  await page.screenshot({ path: path.join(OUT, "09e_chat_evidence_panel.png") });
  console.log("09e_chat_evidence_panel.png");

  // f) real llama3.1 answer with citations + confidence badge
  await sendQuery(page, "What is required for remote access authentication?");
  await page.screenshot({ path: path.join(OUT, "09f_chat_real_answer.png") });
  console.log("09f_chat_real_answer.png");

  // g) admin dashboard in a fresh context
  const ctx2 = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page2 = await ctx2.newPage();
  await login(page2, ADMIN);
  await page2.goto(`${BASE}/admin`, { waitUntil: "networkidle" });
  await page2.waitForTimeout(1500);
  await page2.screenshot({ path: path.join(OUT, "09g_admin.png"), fullPage: true });
  console.log("09g_admin.png");

  await browser.close();
  console.log("all screenshots written");
})().catch((e) => { console.error("FAILED:", e.message); process.exit(1); });
