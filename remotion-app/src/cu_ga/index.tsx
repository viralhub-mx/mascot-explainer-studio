// Lối vào của khuôn cu_ga: npx remotion render src/cu_ga/index.tsx CuGa --props=<props do scripts/khuon_cu_ga.py ghi>
import { registerRoot } from 'remotion';
import { goc } from './vao';

registerRoot(goc({}));
