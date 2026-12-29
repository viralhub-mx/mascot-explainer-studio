// quay_web.mjs — quay một trang web công khai thành mp4, từng khung một. scripts/doan_phim.py gọi, đưa cấu hình JSON qua stdin; in ra một dòng JSON.
// Nói chuyện thẳng với Chrome (giao thức DevTools) bằng WebSocket có sẵn của Node 22 trở lên: không cần cài thêm gói nào.
// Hồ sơ trình duyệt trống, không đăng nhập. Chỉ cho GET/HEAD/OPTIONS đi ra; lệnh gửi dữ liệu, trang theo dõi, máy trong mạng nội bộ đều bị chặn.
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

const C = JSON.parse(readFileSync(0, 'utf8'));
const cho = (ms) => new Promise((r) => setTimeout(r, ms));
let chrome;
const xong = (o) => { chrome?.kill('SIGKILL'); process.stdout.write(JSON.stringify(o) + '\n', () => process.exit(o.loi ? 1 : 0)); };
class Dung extends Error {}

const THEO_DOI = /(^|\.)(google-analytics|googletagmanager|doubleclick|googlesyndication|googleadservices|hotjar|clarity|segment|mixpanel|amplitude|fullstory|sentry|criteo|taboola|outbrain|scorecardresearch|bat\.bing|connect\.facebook)\.(com|net|io|ms)$/i;
const NOI_BO = /^(localhost|.*\.(local|internal|lan|ts\.net)|0\..*|10\..*|127\..*|169\.254\..*|192\.168\..*|172\.(1[6-9]|2\d|3[01])\..*|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\..*|\[.*\])$/i;
const duocDi = (method, url) => {
  if (/^(data|blob|about):/.test(url)) return true;
  let u; try { u = new URL(url); } catch { return false; }
  if (!/^https?:$/.test(u.protocol) || !['GET', 'HEAD', 'OPTIONS'].includes(method) || THEO_DOI.test(u.hostname)) return false;
  return C.thu || !NOI_BO.test(u.hostname);
};

async function chay() {
  chrome = spawn(C.chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${C.hoSo}`, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync', '--mute-audio',
    '--disable-background-networking', '--disable-component-update', '--disable-features=IsolateOrigins,site-per-process,Translate,MediaRouter', '--hide-scrollbars', '--force-color-profile=srgb', '--use-mock-keychain', '--password-store=basic', '--lang=vi', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const dia = await new Promise((ok, hong) => {
    let s = ''; const h = setTimeout(() => hong(new Dung('trình duyệt không mở được')), 30000);
    chrome.stderr.on('data', (d) => { s += d; const m = s.match(/DevTools listening on (ws:\S+)/); if (m) { clearTimeout(h); ok(m[1]); } });
    chrome.on('error', () => hong(new Dung('trình duyệt không mở được')));
    chrome.on('exit', () => hong(new Dung('trình duyệt tắt ngay khi mở')));
  });
  const ws = new WebSocket(dia); await new Promise((ok, hong) => { ws.onopen = ok; ws.onerror = () => hong(new Dung('không nối được trình duyệt')); });
  let so = 0, phien, chan = 0, ma = 0, taiXong; const doi = new Map(), tai = new Promise((r) => { taiXong = r; });
  const goi = (method, params = {}, sessionId = phien) => new Promise((ok, hong) => { const id = ++so; doi.set(id, [ok, hong]); ws.send(JSON.stringify({ id, method, params, sessionId })); });
  ws.onclose = () => doi.forEach(([, hong]) => hong(new Dung('trình duyệt tắt giữa chừng')));
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { const d = doi.get(m.id); doi.delete(m.id); if (d) m.error ? d[1](new Error(m.error.message)) : d[0](m.result); return; }
    if (m.method === 'Fetch.requestPaused') {
      const { requestId, request } = m.params, ok = duocDi(request.method, request.url);
      if (!ok) chan++;
      goi(ok ? 'Fetch.continueRequest' : 'Fetch.failRequest', ok ? { requestId } : { requestId, errorReason: 'BlockedByClient' }).catch(() => {});
    }
    if (m.method === 'Network.responseReceived' && m.params.type === 'Document' && !ma) ma = m.params.response.status;
    if (m.method === 'Page.loadEventFired') taiXong();
    if (m.method === 'Page.javascriptDialogOpening') goi('Page.handleJavaScriptDialog', { accept: false }).catch(() => {});
  };
  const { targetId } = await goi('Target.createTarget', { url: 'about:blank' }, undefined);
  phien = (await goi('Target.attachToTarget', { targetId, flatten: true }, undefined)).sessionId;
  const js = async (f, ...a) => { const r = await goi('Runtime.evaluate', { expression: `(${f})(${a.map((x) => JSON.stringify(x ?? null)).join(',')})`, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Dung('trang không cho chạy lệnh cuộn'); return r.result.value; };
  await goi('Page.enable'); await goi('Network.enable'); await goi('Network.setBypassServiceWorker', { bypass: true }); await goi('Fetch.enable', { patterns: [{ urlPattern: '*' }] });
  await goi('Browser.setDownloadBehavior', { behavior: 'deny' }, undefined).catch(() => {});
  await goi('Page.addScriptToEvaluateOnNewDocument', { source: 'delete window.WebSocket; delete window.EventSource; delete window.RTCPeerConnection; navigator.sendBeacon = () => false; window.open = () => null;' });
  await goi('Emulation.setDeviceMetricsOverride', { width: C.rong, height: C.cao, deviceScaleFactor: C.dpr, mobile: !!C.dienThoai });
  const dh = await goi('Page.navigate', { url: C.url });
  if (dh.errorText) throw new Dung(`không mở được trang (${dh.errorText})`);
  await Promise.race([tai, cho(20000)]); await cho(C.cho * 1000);
  if (ma >= 400) throw new Dung(`trang trả lời lỗi ${ma}, không quay`);
  if (await js(() => [...document.querySelectorAll('input[type=password]')].some((e) => e.getClientRects().length > 0))) throw new Dung('trang đòi đăng nhập, chỉ quay trang công khai');
  if (await js(() => document.body ? document.body.innerText.trim().length + document.images.length * 20 : 0) < 20) throw new Dung('trang trống hoặc chặn máy tự động');
  await js((an) => { const s = document.createElement('style'); s.textContent = `html,body{scroll-behavior:auto!important}*{caret-color:transparent!important}${an ? `${an}{display:none!important}` : ''}`; document.head.append(s); }, C.an);
  // bảng xin cookie đè lên trang: ẩn các khối nổi có tên cookie, consent
  await js(() => { for (const e of document.querySelectorAll('[id*=cookie i],[class*=cookie i],[id*=consent i],[class*=consent i],[id*=gdpr i],[class*=gdpr i]')) if (['fixed', 'sticky'].includes(getComputedStyle(e).position)) e.style.setProperty('display', 'none', 'important'); });
  // chỗ cần cuộn tới: phần tử nhỏ nhất đang hiện có chứa đúng chữ đó
  const tim = (chu) => {
    const g = (x) => x.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim(), c = g(chu);
    const ds = [...document.body.querySelectorAll('*')].filter((e) => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(e.tagName) && e.getClientRects().length && g(e.innerText || '').includes(c));
    const e = ds.sort((a, b) => a.innerText.length - b.innerText.length)[0]; if (!e) return null;
    const r = e.getBoundingClientRect(); return { x: r.left + Math.min(r.width, innerWidth) / 2, y: r.top + scrollY + Math.min(r.height, innerHeight * 0.5) / 2 };
  };
  let dich = C.den ? await js(tim, C.den) : null;
  if (C.den && !dich) throw new Dung(`trên trang không có chữ «${C.den}»`);
  const toi = async () => js((y, h) => Math.max(0, Math.min(document.documentElement.scrollHeight - innerHeight, y === null ? h * 0.6 : y - h * 0.42)), dich ? dich.y : null, C.cao);
  // ảnh tĩnh chụp giữa trang: thanh dính ở mép trên che mất nửa dòng chữ, nên ẩn nó đi (tên trang đã có ở nhãn nguồn)
  const boThanhDinh = () => { for (const e of document.querySelectorAll('body *')) { const p = getComputedStyle(e).position; if (p !== 'fixed' && p !== 'sticky') continue; const r = e.getBoundingClientRect(); if (r.height > 0 && r.top <= 4 && r.bottom > 0 && r.height < innerHeight * 0.4 && r.width > innerWidth * 0.5) e.style.setProperty('display', 'none', 'important'); } };
  // lớp phủ nổi che đúng chỗ cần xem (bảng mời, bảng báo lỗi của phần trợ giúp), thanh nổi dính đáy: ẩn đi
  const boLopPhu = (chu) => {
    const an = (e) => e.style.setProperty('display', 'none', 'important'), g = (x) => x.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim();
    if (chu) {
      const c = g(chu), dich = [...document.body.querySelectorAll('*')].filter((e) => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(e.tagName) && e.getClientRects().length && g(e.innerText || '').includes(c)).sort((x, y) => x.innerText.length - y.innerText.length)[0];
      for (let i = 0; dich && i < 8; i++) {
        const r = dich.getBoundingClientRect(); let e = document.elementFromPoint(Math.min(innerWidth - 2, r.left + Math.min(r.width, innerWidth) / 2), Math.max(1, Math.min(innerHeight - 2, r.top + Math.min(r.height, innerHeight * 0.5) / 2)));
        if (!e || e.contains(dich) || dich.contains(e)) break;
        while (e.parentElement && !e.parentElement.contains(dich)) e = e.parentElement;
        const p = getComputedStyle(e).position; if (r.top < 0 || r.top > innerHeight ? !['fixed', 'absolute'].includes(p) : false) break;
        an(e);
      }
          }
    const moi = [...document.querySelectorAll('body *')].flatMap((e) => e.shadowRoot ? [e, ...e.shadowRoot.querySelectorAll('*')] : [e]);
    for (const e of moi) { const p = getComputedStyle(e).position; if (p !== 'fixed' && p !== 'sticky') continue; const r = e.getBoundingClientRect(); if (r.height > 0 && r.height < innerHeight * 0.6 && (chu && p === 'fixed' || r.top > innerHeight * 0.4 && r.bottom >= innerHeight - 40)) an(e); }
  };
  // trang cuộn trong một khung con cao bằng màn hình: trải khung đó ra để cả trang cuộn được
  const traiTrang = () => {
    const dat = (e, o) => { for (const k in o) e.style.setProperty(k, o[k], 'important'); };
    if (['fixed', 'absolute'].includes(getComputedStyle(document.body).position)) { dat(document.body, { position: 'static', overflow: 'visible', height: 'auto' }); dat(document.documentElement, { overflow: 'visible', height: 'auto' }); } // lớp phủ khoá trang
    for (const e of [...document.querySelectorAll('html,body,body *')]) {
      if (e.clientHeight < innerHeight * 0.5 || e.clientWidth < innerWidth * 0.8 || e.scrollHeight <= e.clientHeight + 4 || (e !== document.documentElement && getComputedStyle(e).overflowY === 'visible')) continue;
      for (let q = e; q; q = q.parentElement) if (Math.abs(q.clientHeight - innerHeight) < innerHeight * 0.5 || q === e) dat(q, { height: 'auto', 'max-height': 'none', overflow: 'visible', ...(['fixed', 'absolute'].includes(getComputedStyle(q).position) ? { position: 'relative' } : {}) });
    }
  };
  // thanh mục nằm ngang dài hơn màn hình: mục nào bị mép phải cắt nửa chừng thì ẩn hẳn mục đó
  const boMucCut = () => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), k = document.createRange();
    const cut = []; while (w.nextNode()) { const n = w.currentNode; if (!n.data.trim() || !n.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; k.selectNodeContents(n); for (const r of k.getClientRects()) if (r.left < innerWidth - 1 && r.left > 1 && r.right > innerWidth + 1 && r.height < 60) { cut.push(n.parentElement); break; } }
    for (let e of cut) { while (e.parentElement && e.parentElement !== document.body && e.parentElement.getBoundingClientRect().width <= e.getBoundingClientRect().width + 40 && e.parentElement.getBoundingClientRect().right > innerWidth + 1) e = e.parentElement; e.style.setProperty('visibility', 'hidden', 'important'); }
  };
  // mép trên không cắt ngang dòng chữ nào: lùi lên tới đầu dòng đang bị cắt, chừa một khe nhỏ
  const dauDong = (y) => {
    window.scrollTo(0, y); const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), k = document.createRange(), ds = [];
    while (w.nextNode()) { const n = w.currentNode; if (!n.data.trim() || !n.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; k.selectNodeContents(n); for (const r of k.getClientRects()) if (r.width > 1 && r.height < innerHeight * 0.3 && r.bottom > -innerHeight && r.top < innerHeight) ds.push([r.top + scrollY, r.bottom + scrollY]); }
    let v = y; for (let i = 0; i < 8; i++) { const c = ds.filter(([a, b]) => a < v && b > v); if (!c.length) break; v = Math.min(...c.map(([a]) => a)); }
    const tren = Math.max(0, ...ds.map(([, b]) => b).filter((b) => b <= v)); // đuôi chữ của dòng phía trên
    return v === y ? Math.ceil(y) : Math.max(0, Math.min(Math.floor(v), Math.max(Math.ceil(tren), Math.floor(v) - 6)));
  };
  // mép dưới cũng vậy: hạ xuống hết dòng đang bị cắt. Trả chiều cao ảnh mới
  const cuoiDong = (y, h) => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), k = document.createRange(), ds = [];
    while (w.nextNode()) { const n = w.currentNode; if (!n.data.trim() || !n.parentElement.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; k.selectNodeContents(n); for (const r of k.getClientRects()) if (r.width > 1 && r.right > 1 && r.left < innerWidth - 1 && r.height < h * 0.3) ds.push([r.top + scrollY + r.height * 0.06, r.bottom + scrollY - r.height * 0.06]); }
    let v = y + h; for (let i = 0; i < 8; i++) { const c = ds.filter(([a, b]) => a < v && b > v); if (!c.length) break; v = Math.max(...c.map(([, b]) => b)); }
    if (v === y + h) return h; // không cắt dòng nào
    const duoi = Math.min(Infinity, ...ds.map(([a]) => a).filter((a) => a >= v)), het = document.documentElement.scrollHeight;
    return Math.ceil(Math.min(het, duoi, v + 6)) - y;
  };
  // chỗ từng dòng chữ và đoạn cần xem trên ảnh, theo phần của ảnh (scripts/dong_chu.py)
  const cacDong = (chu) => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), k = document.createRange(), ds = [], W = innerWidth, H = innerHeight, f = (v) => +v.toFixed(5);
    const hien = (e, r) => { const q = document.elementFromPoint(Math.max(1, Math.min(W - 2, (r.left + r.right) / 2)), Math.max(1, Math.min(H - 2, (r.top + r.bottom) / 2))); return !q || q.contains(e) || e.contains(q) || !['fixed', 'sticky'].some((p) => { for (let x = q; x; x = x.parentElement) if (getComputedStyle(x).position === p) return !x.contains(e); return false; }); }; // chữ khuất dưới thanh dính thì không tính
    while (w.nextNode()) {
      const n = w.currentNode, e = n.parentElement; if (!n.data.trim() || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      const cs = getComputedStyle(e);
      const tu = []; for (const m of n.data.matchAll(/\S+/g)) { k.setStart(n, m.index); k.setEnd(n, m.index + m[0].length); const q = k.getBoundingClientRect(); tu.push([q.left, (q.top + q.bottom) / 2, m[0]]); }
      k.selectNodeContents(n);
      for (const r of k.getClientRects()) if (r.width > 1 && r.height > 3 && r.bottom > 1 && r.top < H - 1 && r.right > 1 && r.left < W - 1 && hien(e, r)) ds.push([f(Math.max(0, r.left / W)), f(r.top / H), f(Math.min(1, r.right / W)), f(r.bottom / H), +parseFloat(cs.fontSize).toFixed(1), tu.filter(([x, y]) => y > r.top && y < r.bottom && x >= r.left - 1 && x <= r.right + 1).map((q) => q[2]).join(' ')]);
    }
    let vung = null;
    if (chu) {
      const g = (x) => x.normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim(), c = g(chu);
      let e = [...document.body.querySelectorAll('*')].filter((q) => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(q.tagName) && q.getClientRects().length && g(q.innerText || '').includes(c)).sort((a, b) => a.innerText.length - b.innerText.length)[0];
      while (e && e !== document.body && getComputedStyle(e).display.startsWith('inline')) e = e.parentElement;
      if (e) { const r = e.getBoundingClientRect(), y0 = Math.max(0, r.top), y1 = Math.min(H, r.bottom), x0 = Math.max(0, r.left), x1 = Math.min(W, r.right); if (y1 - y0 > 6 && x1 - x0 > 6) vung = [f(x0 / W), f(y0 / H), f((x1 - x0) / W), f((y1 - y0) / H)]; }
    }
    return { dong: ds, vung };
  };
  if (C.chup && await js(() => document.documentElement.scrollHeight <= innerHeight + 4)) { await js(traiTrang); await cho(300); if (C.den) dich = (await js(tim, C.den)) || dich; }
  let Y = await toi();
  await js((y) => { window.scrollTo(0, y); }, Y); await cho(900); // cho ảnh tải muộn hiện ra, trang có thể dài thêm
  if (C.den) dich = (await js(tim, C.den)) || dich;
  Y = await toi();
  if (C.chup) { // một ảnh tĩnh đúng chỗ cần xem; không khai chữ cần tới thì chụp đầu trang
    if (dich) {
      await js((y) => { window.scrollTo(0, y); }, Y); await cho(300);
      await js(boThanhDinh); await js(boLopPhu, C.den); dich = (await js(tim, C.den)) || dich; Y = await toi();
      if (dich.y > Y + C.cao || dich.y < Y) { await js(traiTrang); await cho(300); await js(boLopPhu, C.den); }
      dich = (await js(tim, C.den)) || dich; Y = await toi(); // bỏ thanh đầu trang làm trang ngắn lại
      Y = await js(dauDong, Y);
    }
    let y0 = dich ? Y : 0;
    await js((y) => { window.scrollTo(0, y); }, y0); await cho(500);
    if (!dich) await js(boLopPhu, null);
    let cao = C.cao;
    for (let i = 0; i < 3; i++) { // đổi chiều cao thì trang có thể xếp lại: soát lại mép dưới
      const c = await js(cuoiDong, y0, cao); if (c === cao || c > C.cao * 1.4) break;
      cao = c; await goi('Emulation.setDeviceMetricsOverride', { width: C.rong, height: cao, deviceScaleFactor: C.dpr, mobile: !!C.dienThoai }); await js((y) => { window.scrollTo(0, y); }, y0); await cho(300); await js(boLopPhu, dich ? C.den : null); y0 = await js(() => scrollY);
    }
    await js(boMucCut);
    const { data } = await goi('Page.captureScreenshot', { format: 'png' }), { dong, vung } = await js(cacDong, dich ? C.den : null);
    writeFileSync(C.ra, Buffer.from(data, 'base64'));
    return xong({ tieu_de: await js(() => document.title), chan, dong, ...(vung ? { vung } : {}), ...(dich ? { cho: { x: +(dich.x / C.rong).toFixed(3), y: +((dich.y - y0) / cao).toFixed(3) } } : {}) });
  }
  await js(() => { window.scrollTo(0, 0); }); await cho(400); await js(boMucCut);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(C.fps), '-i', '-', '-an', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', C.ra], { stdio: ['pipe', 'ignore', 'inherit'] });
  const het = new Promise((ok, hong) => { ff.on('exit', (m) => (m ? hong(new Dung('ffmpeg không ghép được phim')) : ok())); ff.on('error', () => hong(new Dung('không có ffmpeg'))); });
  het.catch(() => {}); ff.stdin.on('error', () => {});
  if (Y > 0) { // chỗ dừng: mép dưới của thanh dính đầu trang (hay mép trên màn hình) không cắt ngang dòng chữ nào
    const thanh = await js((y) => new Promise((r) => { window.scrollTo(0, y); requestAnimationFrame(() => requestAnimationFrame(() => { let d = 0; for (const e of document.querySelectorAll('body *')) { const p = getComputedStyle(e).position; if (p !== 'fixed' && p !== 'sticky') continue; const q = e.getBoundingClientRect(); if (q.height > 0 && q.top <= 4 && q.bottom > 0 && q.height < innerHeight * 0.4 && q.width > innerWidth * 0.5) d = Math.max(d, q.bottom); } r(d); })); }), Y);
    Y = Math.max(0, (await js(dauDong, Y + thanh)) - thanh);
    await js(() => { window.scrollTo(0, 0); }); await cho(300);
  }
  const n = C.khung, dau = Math.min(0.5, n / C.fps / 6) * C.fps, cuoi = n * 0.62; // đứng yên một chút, cuộn tới nơi, rồi đứng cho người xem đọc
  let cu = null;
  for (let i = 0; i < n; i++) {
    const k = Math.max(0, Math.min(1, (i - dau) / (cuoi - dau))), e = k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2, y = Math.round(Y * e * C.dpr) / C.dpr;
    if (y !== cu) { await js((v) => new Promise((r) => { window.scrollTo(0, v); requestAnimationFrame(() => requestAnimationFrame(r)); }), y); cu = y; }
    const { data } = await goi('Page.captureScreenshot', { format: 'jpeg', quality: 94, optimizeForSpeed: true });
    if (!ff.stdin.write(Buffer.from(data, 'base64'))) await Promise.race([new Promise((r) => ff.stdin.once('drain', r)), het]);
  }
  const { dong, vung } = await js(cacDong, dich ? C.den : null); // chữ trên màn lúc đã cuộn tới nơi
  ff.stdin.end(); await het;
  const td = await js(() => document.title);
  xong({ tieu_de: td, chan, mep: 2, dong, ...(vung ? { vung } : {}), ...(dich ? { cho: { x: +(dich.x / C.rong).toFixed(3), y: +((dich.y - Y) / C.cao).toFixed(3) } } : {}) });
}
chay().catch((e) => xong({ loi: e instanceof Dung ? e.message : `lỗi khi quay: ${e.message}` }));
