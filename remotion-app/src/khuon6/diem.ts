// Vật mà cú chạm: vị trí tính ở MỘT chỗ, thẻ và cú cùng đọc (toạ độ khung gốc 1080×1920).
import { Canh, eio, eo, lerp, P, ring } from './nen';
export const TEAR = { px: 214, py: 1045, gx: 684, gy: 822 }; // chốt xé (trái dưới) và chỗ hai nắm tay giữ mép
export const taut = (s: number, M: any) => P(s, M.grab, M.rip - M.grab);
/** kéo căng dần rồi rách hẳn đúng chữ "hụt" */
export const tearAng = (s: number, M: any) => (s < M.grab ? 0 : 2.3 * Math.pow(taut(s, M), 1.15) + 0.12 * taut(s, M) * Math.sin(s * 38) * (s < M.rip ? 1 : 0) + 2.2 * Math.pow(P(s, M.rip - 0.02, 0.12), 1.2));
export const tearDx = (s: number, M: any) => 20 * P(s, M.rip - 0.02, 0.12);
export const CARD14 = { x: 262, y: 470, w: 770, h: 290 };
export const BOARD_X = 424, KNOCK_Y = 790;
/** rèm (mở đầu keo_rem): đầu dây ở x cố định; y theo lực kéo. m.nam = nắm dây, m.keo = rèm sập xuống hết */
export const DAY_X = 946;
export const remK = (s: number, c: Canh) => 0.1 * eo(P(s, c.m.nam, 0.16)) + 0.9 * Math.pow(P(s, c.m.keo - 0.16, 0.24), 1.6);
export const remY = (s: number, c: Canh) => lerp(600, 770, remK(s, c)) + 10 * ring(s - c.m.keo - 0.08, 0.12, 20);
/** cần gạt (cong_tac): núm đi từ X0 sang X1 trong 0,3 s; trò gat_can dùng đúng x = X0, dx = X1 - X0 */
export const GAT_X0 = 220, GAT_X1 = 860, GAT_Y = 549;
export const gatK = (s: number, c: Canh) => eio(P(s, c.m.gat - 0.1, 0.3));
/** cọc tiền thứ 10 (chia_xu) bị đẩy đi XU_DAY điểm ảnh; trò day_xu dùng dx = XU_DAY */
export const XU_DAY = 100;
export const xuK = (s: number, c: Canh) => eio(P(s, c.m.tach - 0.3, 0.42));
