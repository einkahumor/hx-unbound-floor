// The published builder page (or a local one) in a headless Chromium, as a user would: picks the stock file, sets boxes, builds, downloads.
//   node page_live.mjs URL STOCK.hxf [opt=0|1 ...] [tag=TEXT]
// Prints the page's model line, the boxes that are on, its result line and the MD5 of the file it hands out next to the one the page says.
// Needs Node 22 or newer and a Chromium (CHROME=..., or playwright's chrome-headless-shell in the cache); no packages. page_build.py does
// the same with playwright. The stock file stays in the local browser. Opt names: the page's data-opt.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readdirSync, readFileSync, rmSync, existsSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

const [url, stock, ...sets] = process.argv.slice(2);
if (!url || !stock) { console.error("usage: node page_live.mjs URL STOCK.hxf [opt=0|1 ...] [tag=TEXT]"); process.exit(2); }
function chrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), "Library/Caches/ms-playwright");
  for (const d of existsSync(base) ? readdirSync(base).filter(x => x.startsWith("chromium_headless_shell")).sort().reverse() : [])
    for (const e of readdirSync(join(base, d))) {
      const p = join(base, d, e, "chrome-headless-shell");
      if (existsSync(p)) return p;
    }
  throw new Error("no Chromium: set CHROME");
}
const dir = mkdtempSync(join(tmpdir(), "page_live_")), down = join(dir, "down");
const proc = spawn(chrome(), ["--remote-debugging-port=0", "--user-data-dir=" + join(dir, "profile"), "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const wsUrl = await new Promise((ok, no) => {
  let s = "";
  proc.stderr.on("data", d => { s += d; const m = s.match(/ws:\/\/\S+/); if (m) ok(m[0]); });
  proc.on("exit", c => no(new Error("Chromium ended: " + c + " " + s.slice(-300))));
});
const ws = new WebSocket(wsUrl);
await new Promise(ok => ws.addEventListener("open", ok));
let id = 0;
const open = new Map();
ws.addEventListener("message", e => {
  const m = JSON.parse(e.data);
  if (m.id) { const [ok, no] = open.get(m.id); open.delete(m.id); m.error ? no(new Error(m.error.message)) : ok(m.result); }
  else if (m.method === "Runtime.exceptionThrown") console.log("PAGE ERROR:", m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
  else if (m.method === "Network.responseReceived" && m.params.response.status >= 400) console.log("HTTP", m.params.response.status, m.params.response.url);
});
const send = (method, params = {}, sessionId) => new Promise((ok, no) => { open.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params, sessionId })); });
let bad = 1;
try {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId: s } = await send("Target.attachToTarget", { targetId, flatten: true });
  const js = async e => {
    const r = await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true }, s);
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const until = async (e, seconds) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await new Promise(r => setTimeout(r, 500))) if (await js(e)) return;
    throw new Error("still not after " + seconds + " s: " + e);
  };
  for (const d of ["Runtime", "Network", "DOM"]) await send(d + ".enable", {}, s);
  await send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: down });
  await send("Page.navigate", { url }, s);
  await until("document.readyState === 'complete' && !!document.getElementById('stock')", 60);
  const { root } = await send("DOM.getDocument", {}, s), { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector: "#stock" }, s);
  await send("DOM.setFileInputFiles", { files: [stock], nodeId }, s);
  await until("document.getElementById('modelStatus').className !== 'status'", 60);
  console.log("model:", await js("document.getElementById('modelStatus').innerText"));
  for (const x of sets) {
    const [o, v] = x.split("=");
    if (o === "tag") { await js(`(() => { const e = document.getElementById("tag"); e.value = ${JSON.stringify(v)}; e.dispatchEvent(new Event("input")); })()`); continue; }
    await js(`(() => { const e = document.querySelector('[data-opt="${o}"]'); if (e.checked !== ${v === "1"}) e.click(); })()`);
  }
  await js("(() => { const e = document.getElementById('agree'); if (!e.checked) e.click(); })()");
  console.log("boxes:", await js("Array.from(document.querySelectorAll('[data-opt]')).filter(e => e.offsetParent && e.checked).map(e => e.dataset.opt).join(' ')"));
  if (await js("document.getElementById('buildBtn').disabled")) throw new Error("the build button is off");
  const t0 = Date.now();
  await js("document.getElementById('buildBtn').click()");
  await until("/ (ok|bad|warnText)$/.test(document.getElementById('buildStatus').className)", 1800);
  console.log(`status (${Math.round((Date.now() - t0) / 1000)} s):`, await js("document.getElementById('buildStatus').innerText"));
  if (await js("document.getElementById('dlRow').hidden")) console.log("log:", await js("document.getElementById('log').textContent.slice(-1500)"));
  else {
    const said = (await js("document.getElementById('dlMd5').textContent")).replace("MD5 ", ""), size = await js("fetch(document.getElementById('dlLink').href).then(r => r.blob()).then(b => b.size)");
    await js("document.getElementById('dlLink').click()");
    let f;
    for (let i = 0; i < 120 && !f; i++) {
      await new Promise(r => setTimeout(r, 500));
      f = existsSync(down) && readdirSync(down).map(x => join(down, x)).find(x => readFileSync(x).length === size);
    }
    if (!f) throw new Error("no download");
    const md5 = createHash("md5").update(readFileSync(f)).digest("hex");
    console.log("file:", f.split("/").pop(), size, "bytes, MD5", md5, md5 === said ? "as the page says" : "but the page says " + said);
    bad = md5 === said ? 0 : 1;
  }
} finally {
  ws.close();
  proc.kill();
  await new Promise(r => setTimeout(r, 500));
  rmSync(dir, { recursive: true, force: true });
}
process.exit(bad);
