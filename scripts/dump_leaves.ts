/** 导出某镜头的 Layout Tree 叶子（供 tightness_check.py / 人工核对坐标）：
 *   SCENE=s03 npx esbuild ... 然后 node dump_leaves.js
 *   （拷到项目的 src/design/ 下跑，输出 LEAVES=[{...}]） */
import {SCENES} from './scenes';
const which = process.env.SCENE || SCENES[0].id;
const s = SCENES.find((x) => x.id === which)!;
const out = s.leaves.map((l) => ({id: l.id, x: l.x, y: l.y, w: l.w, h: l.h, kind: l.kind, parent: l.parent, allowTouch: l.allowTouch}));
console.log('LEAVES=' + JSON.stringify(out));
