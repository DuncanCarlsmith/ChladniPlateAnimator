// Checks of the solver against exact and published frequency parameters.
// Output goes to the console and to test_results.txt beside this file.
// Reference values (recalled, not looked up again in this session):
//   Free square, nu = 0.3, omega L^2 sqrt(rho h / D), L the full side (Leissa 1973):
//     13.468, 19.596, 24.270, 34.801 (pair), 61.093 (pair). In units of the half side: one quarter.
//   Supported rectangle, half sides 1 and b (exact): lambda^2 = (pi^2 / 4)(m^2 + n^2 / b^2).
//   Clamped circle, radius 1 (exact, Bessel): 10.2158, 21.260 (pair), 34.877 (pair), 39.771.
//   Free circle, nu = 0.3 (exact, Bessel): 5.358 (pair), 9.003, 12.439 (pair), 20.475 (pair), 21.835 (pair).
//   Clamped square, full side L: 35.985, 73.394 (pair), 108.217. One quarter in units of the half side.
const fs = require('fs'), path = require('path');
const S = require('../source/solver.js');
// A case passes if the largest relative difference from the reference values is below this number.
const TOLERANCE = 2e-3;
let failures = 0;
const lines = [];
const log = s => { console.log(s); lines.push(s); };
function check(label, shape, edge, nu, ref, N) {
  const t0 = process.hrtime.bigint();
  const m = S.solvePlate(shape, edge, N, nu);
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  const got = ref.map((_, k) => Math.sqrt(m.Lambda[m.rigidCount + k]));
  const worst = Math.max(...got.map((v, k) => Math.abs(v - ref[k]) / ref[k]));
  log(`${label}: degree ${N}, ${m.nF} functions, ${m.nM} kept, rigid ${m.rigidCount}, ${m.quadraturePoints} points, ${ms.toFixed(0)} ms`);
  log('  computed  ' + got.map(v => v.toFixed(4)).join('  '));
  log('  reference ' + ref.map(v => v.toFixed(4)).join('  '));
  log(`  largest relative difference ${(worst * 100).toFixed(3)}%  ${worst < TOLERANCE ? 'PASS' : 'FAIL'}`);
  if (!(worst < TOLERANCE)) failures++;
  return m;
}
const N = 14;
check('free square, nu 0.3', S.makeShape('square'), 'free', 0.3, [13.468, 19.596, 24.270, 34.801, 34.801, 61.093, 61.093].map(v => v / 4), N);
const b = 0.6, exact = [];
for (let m = 1; m <= 6; m++) for (let n = 1; n <= 6; n++) exact.push(Math.PI ** 2 / 4 * (m * m + n * n / (b * b)));
exact.sort((p, q) => p - q);
check('supported rectangle, b 0.6', S.makeShape('rectangle', b), 'supported', 0.3, exact.slice(0, 8), N);
check('clamped circle', S.makeShape('circle'), 'clamped', 0.3, [10.2158, 21.260, 21.260, 34.877, 34.877, 39.771], N);
check('free circle, nu 0.3', S.makeShape('circle'), 'free', 0.3, [5.358, 5.358, 9.003, 12.439, 12.439, 20.475, 20.475, 21.835, 21.835], N);
check('clamped square', S.makeShape('square'), 'clamped', 0.3, [35.985, 73.394, 73.394, 108.217].map(v => v / 4), N);
// Supported equilateral triangle, side L (exact): fundamental omega L^2 sqrt(rho h / D) = 16 pi^2 / 3.
// The triangle here has circumradius 1, so L^2 = 3.
check('supported triangle', S.makeShape('triangle'), 'supported', 0.3, [16 * Math.PI ** 2 / 9], N);
// Timings and mode counts for the other outlines (no reference values).
for (const [name, edge] of [['triangle', 'free'], ['triangle', 'clamped'], ['polygon', 'free'], ['polygon', 'clamped'], ['ellipse', 'supported']]) {
  const t0 = process.hrtime.bigint();
  const m = S.solvePlate(S.makeShape(name, 0.6, 6), edge, N, 0.33);
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  log(`${name} ${edge}: ${m.nM} of ${m.nF} kept, rigid ${m.rigidCount}, ${m.quadraturePoints} points, ${ms.toFixed(0)} ms, first lambda^2 ${[0, 1, 2].map(k => Math.sqrt(m.Lambda[m.rigidCount + k]).toFixed(3)).join(' ')}`);
}
// Drive point clamp: a point outside the triangle is moved onto it.
const tri = S.makeShape('triangle');
const p = S.clampToShape(tri, 0.9, 0.9, 0);
log(`clamp (0.9, 0.9) to triangle -> (${p[0].toFixed(3)}, ${p[1].toFixed(3)}), inside measure ${S.insideMeasure(tri, p[0], p[1]).toExponential(1)}`);
fs.writeFileSync(path.join(__dirname, 'test_results.txt'), lines.join('\n') + '\n');
// A failed case gives a nonzero exit status.
if (failures > 0) { console.log(failures + ' case(s) FAILED'); process.exitCode = 1; }
