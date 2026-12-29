// ve_khung.mjs — vẽ vài khung tĩnh: đóng gói một lần, mở trình duyệt một lần. scripts/anh_thu.py gọi, đưa cấu hình JSON qua stdin:
// {"app", "vao": lối vào, "phim": tên phim, "props": file, "khung": [[số khung, file ra], …]}
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';

const C = JSON.parse(readFileSync(0, 'utf8')), r = createRequire(`${C.app}/package.json`);
const { bundle } = r('@remotion/bundler'), { selectComposition, renderStill, openBrowser } = r('@remotion/renderer');
const inputProps = JSON.parse(readFileSync(C.props, 'utf8'));
const serveUrl = await bundle({ entryPoint: `${C.app}/${C.vao}`, publicDir: `${C.app}/public`, rootDir: C.app });
const trinhDuyet = await openBrowser('chrome');
try {
  const composition = await selectComposition({ serveUrl, id: C.phim, inputProps, puppeteerInstance: trinhDuyet }), viec = [...C.khung];
  await Promise.all([1, 2, 3].map(async () => {
    while (viec.length) {
      const [k, output] = viec.shift();
      await renderStill({ serveUrl, composition, inputProps, frame: Math.max(0, Math.min(composition.durationInFrames - 1, k)), output, imageFormat: 'jpeg', jpegQuality: 88, puppeteerInstance: trinhDuyet });
    }
  }));
} finally {
  await trinhDuyet.close({ silent: true });
}
process.exit(0);
