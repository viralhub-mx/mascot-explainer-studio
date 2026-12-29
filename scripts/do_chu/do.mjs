// do.mjs — đo hộp chữ thật trên khung hình của khuôn v6. scripts/ne_chu.py gọi, đưa JSON qua stdin:
// {"app", "chrome", "tam": thư mục tạm, "k6", "boCu"?, "viec": [{"khung": [số khung], "tro"?, "thu"?}]} -> [{"chu": [mỗi khung [[x0,y0,x1,y1,chữ], …]], "hinh": [mỗi khung [[src,x0,y0,x1,y1,rộng gốc,cao gốc], …]], "bieu": hộp biểu tượng, "cu": […]}]
// Không ra mạng: chỉ mở một trang trống trong máy, chữ và phông lấy từ repo.
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const C = JSON.parse(readFileSync(0, 'utf8')), r = createRequire(`${C.app}/package.json`), day = dirname(fileURLToPath(import.meta.url)), nm = `${C.app}/node_modules`;
await r('esbuild').build({ entryPoints: [`${day}/ve.tsx`], bundle: true, platform: 'node', format: 'cjs', loader: { '.json': 'json' }, jsx: 'automatic', outfile: `${C.tam}/ve.cjs`, logLevel: 'error',
  alias: { remotion: resolve(day, 'remotion_gia.ts'), react: `${nm}/react`, 'react-dom': `${nm}/react-dom` } });
globalThis.PROPS = { k6: C.k6 };
createRequire(import.meta.url)(`${C.tam}/ve.cjs`);
const ra = globalThis.RA(C.viec), pub = pathToFileURL(`${C.app}/public/`).href;

writeFileSync(`${C.tam}/t.html`, `<!doctype html><meta charset="utf-8"><base href="${pub}"><style>html,body{margin:0}img{display:inline}
${[['400', 'Regular'], ['600', 'SemiBold'], ['700', 'Bold'], ['800', 'ExtraBold'], ['900', 'Black']].map(([w, f]) => `@font-face{font-family:'Be Vietnam Pro';font-weight:${w};src:url(fonts/BeVietnamPro-${f}.ttf)}`).join('')}</style><div id="g" style="position:relative;width:1080px;height:1920px;overflow:hidden"></div>`);
const chrome = spawn(C.chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${C.tam}/ho_so`, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--hide-scrollbars', '--allow-file-access-from-files', '--use-mock-keychain', '--password-store=basic', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
process.on('exit', () => chrome.kill('SIGKILL'));
const hong = (x) => { process.stderr.write(`${x}\n`); process.exit(1); };
setTimeout(() => hong('đo hộp chữ quá giờ'), 90000).unref();
const dia = await new Promise((ok) => { let s = ''; chrome.stderr.on('data', (d) => { s += d; const m = s.match(/DevTools listening on (ws:\S+)/); if (m) ok(m[1]); }); chrome.on('exit', () => hong('trình duyệt tắt ngay khi mở')); });
const ws = new WebSocket(dia); await new Promise((ok) => { ws.onopen = ok; ws.onerror = () => hong('không nối được trình duyệt'); });
let so = 0, phien; const doi = new Map();
let xongTai; const tai = new Promise((q) => { xongTai = q; });
ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.method === 'Page.loadEventFired') xongTai(); const d = doi.get(m.id); if (d) { doi.delete(m.id); m.error ? hong(m.error.message) : d(m.result); } };
const goi = (method, params = {}) => new Promise((ok) => { const id = ++so; doi.set(id, ok); ws.send(JSON.stringify({ id, method, params, sessionId: phien })); });
const { targetId } = await goi('Target.createTarget', { url: 'about:blank' });
phien = (await goi('Target.attachToTarget', { targetId, flatten: true })).sessionId;
await goi('Page.enable');
await goi('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
await goi('Page.navigate', { url: pathToFileURL(`${C.tam}/t.html`).href }); await tai;
const js = async (f, ...a) => { const q = await goi('Runtime.evaluate', { expression: `(${f})(${a.map((x) => JSON.stringify(x)).join(',')})`, returnByValue: true, awaitPromise: true }); if (q.exceptionDetails) hong(q.exceptionDetails.exception?.description || 'lỗi trong trang'); return q.result.value; };
await js(async () => { await Promise.all([400, 600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px "Be Vietnam Pro"`, 'Tiếng Việt ạ ỹ ữ ậ'))); if (!document.fonts.check('900 40px "Be Vietnam Pro"')) throw new Error('không nạp được phông'); });
const do1 = async (html, boCu) => {
  const g = document.getElementById('g'); g.innerHTML = html;
  await Promise.all([...g.querySelectorAll('img')].map((i) => i.decode().catch(() => {})));
  const mo = (e) => { let o = 1; for (let q = e; q && q !== g; q = q.parentElement) o *= +getComputedStyle(q).opacity; return o; };
  // chữ có đang lộ ra không: đi từ lớp trên cùng xuống tại giữa hộp, gặp ảnh hay nền đặc trước khi gặp chữ thì là bị che
  // boCu: bỏ qua chính con cú (đang vẽ ở chỗ CŨ), không thì chữ, biểu tượng nằm sau nó bị tính là không có và máy chọn đúng chỗ đang che
  const lo = (e, x, y) => {
    if (x < 1 || x > 1079 || y < 1 || y > 1919) return false;
    for (const q of document.elementsFromPoint(x, y)) {
      if (q === e || e.contains(q)) return true;
      if (q.contains(e) || boCu && q.tagName === 'IMG' && /^mascot/.test(q.getAttribute('src') || '')) { continue; }
      const c = getComputedStyle(q), m = c.backgroundColor.match(/[\d.]+/g) || [];
      if (q.tagName === 'IMG' || ((m.length === 3 || +m[3] > 0.9) && +c.opacity > 0.9) || /gradient/.test(c.backgroundImage)) return false;
    }
    return false;
  };
  const chu = [], w = document.createTreeWalker(g, NodeFilter.SHOW_TEXT), k = document.createRange();
  while (w.nextNode()) {
    const n = w.currentNode, e = n.parentElement; if (!n.data.trim() || mo(e) < 0.35) continue;
    k.selectNodeContents(n);
    for (const b of k.getClientRects()) if (b.width > 2 && b.height > 2 && [0.5, 0.2, 0.8].some((u) => lo(e, b.left + b.width * u, b.top + b.height / 2))) chu.push([b.left, b.top, b.right, b.bottom, n.data.trim()]);
  }
  // biểu tượng trên thẻ: cú nên tránh, không bắt buộc
  const bieu = [...g.querySelectorAll('svg')].flatMap((e) => { const b = e.getBoundingClientRect(); return b.width > 28 && b.width < 180 && b.height > 28 && b.height < 180 && mo(e) > 0.35 && lo(e, b.left + b.width / 2, b.top + b.height / 2) ? [[b.left, b.top, b.right, b.bottom, '']] : []; });
  const hinh = [...g.querySelectorAll('img')].map((i) => { const b = i.getBoundingClientRect(), p = i.parentElement.getBoundingClientRect(); return [decodeURI(i.getAttribute('src')), b.left, b.top, b.right, b.bottom, i.naturalWidth, i.naturalHeight, getComputedStyle(i).objectFit, getComputedStyle(i).objectPosition, p.left, p.top, p.right, p.bottom]; });
  return { chu, hinh, bieu };
};
const out = [];
for (const v of ra) { const d = []; for (const h of v.khung) d.push(await js(do1, h, !!C.boCu)); out.push({ chu: d.map((x) => x.chu), hinh: d.map((x) => x.hinh), bieu: d.map((x) => x.bieu), cu: v.cu }); }
process.stdout.write(JSON.stringify(out), () => process.exit(0));
