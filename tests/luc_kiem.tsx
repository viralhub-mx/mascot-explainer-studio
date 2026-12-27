// tests/test_luc.py gọi: node <bó>.cjs <props.json> <việc.json>. Việc: { ham: true } in đường chuyển động gốc; { khung: [..] } vẽ từng khung và trạng thái cú
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Khuon6 } from '../remotion-app/src/khuon6/Khuon6';
import { owlState } from '../remotion-app/src/khuon6/cu';
import { conCach, khuyu, laoToi, lun, nga, nhun, roi } from '../remotion-app/src/khuon6/luc';
const g = globalThis as any, viec = g.VIEC, ra: any = {};
if (viec.ham) {
  const va = 4.0, fs = Array.from({ length: 41 }, (_, i) => i - 20), s = (f: number) => (120 + f) / 30;
  ra.f = fs; ra.lao = fs.map((f) => laoToi(s(f), va)); ra.cach = fs.map((f) => conCach(s(f), va, 100)); ra.nga = fs.map((f) => nga(s(f), va)); ra.nhe = fs.map((f) => lun(s(f), va)); ra.manh = fs.map((f) => lun(s(f), va, true));
  ra.nhun = fs.map((f) => nhun(s(f), va)); ra.khuyu = fs.map((f) => khuyu(s(f), va)); ra.roi = fs.map((f) => roi(s(f), va));
}
if (viec.khung) ra.khung = viec.khung.map((f: number) => { g.KHUNG = f; return { f, cu: owlState(f / 30), html: viec.html ? renderToStaticMarkup(<Khuon6 />) : '' }; });
console.log(JSON.stringify(ra));
