// Plate solver for the Chladni driven-plate page.
// Method: Rayleigh-Ritz for a thin (Kirchhoff) plate of convex outline with a free,
// supported (hinged) or clamped edge. Lengths are in units of the scale length a, and
// every outline fits in the square -1..1.
// Trial functions: psi = g(x, y) p_i(xi) p_j(eta), i + j <= N, where p are orthonormal
// Legendre polynomials in coordinates xi, eta that run from -1 to 1 across the bounding
// box of the outline, and g = 1 (free), f (supported) or f^2 (clamped), with f a
// polynomial that is zero on the edge and positive inside.
// The eigenproblem K c = Lambda M c gives Lambda = (lambda^2)^2, with
// lambda^2 = omega a^2 sqrt(rho h / D).

// Numerical settings of the solver.
const SOLVER = {
  rigidTolerance: 1e-6,     // solutions with Lambda below this are rigid motions
  massTolerance: 1e-11,     // combinations of trial functions with relative norm below this are dropped
  ellipsePoints: 96,        // points along an ellipse used for drawing
  jacobiSweeps: 60,         // most sweeps of the Jacobi eigenvalue iteration
  jacobiTolerance: 1e-26    // off-diagonal sum of squares, relative to the diagonal, at which it stops
};

// Return the nodes and weights of Gauss-Legendre quadrature with n points on -1..1.
function gaussLegendre(n) {
  const x = new Float64Array(n), w = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    // Start Newton's iteration from the Chebyshev estimate of root k.
    let z = Math.cos(Math.PI * (k + 0.75) / (n + 0.5)), dp = 1;
    for (let it = 0; it < 100; it++) {
      // Evaluate P_n(z) by the three-term recurrence.
      let p0 = 1, p1 = z;
      for (let m = 2; m <= n; m++) { const p2 = ((2 * m - 1) * z * p1 - (m - 1) * p0) / m; p0 = p1; p1 = p2; }
      dp = n * (z * p1 - p0) / (z * z - 1);
      const dz = p1 / dp;
      z -= dz;
      if (Math.abs(dz) < 1e-15) break;
    }
    x[k] = z;
    w[k] = 2 / ((1 - z * z) * dp * dp);
  }
  return { x, w };
}

// Fill P, D1, D2 (length N+1) with the orthonormal Legendre polynomials of degree 0..N
// at the point z and their first and second derivatives.
function legendreAt(N, z, P, D1, D2) {
  P[0] = 1; D1[0] = 0; D2[0] = 0;
  if (N >= 1) { P[1] = z; D1[1] = 1; D2[1] = 0; }
  for (let d = 2; d <= N; d++) {
    // Recurrences for P_d and its derivatives: P_d' = P_{d-2}' + (2d-1) P_{d-1}.
    P[d] = ((2 * d - 1) * z * P[d - 1] - (d - 1) * P[d - 2]) / d;
    D1[d] = D1[d - 2] + (2 * d - 1) * P[d - 1];
    D2[d] = D2[d - 2] + (2 * d - 1) * D1[d - 1];
  }
  for (let d = 0; d <= N; d++) {
    // Scale so that the integral of p_d^2 over -1..1 is 1.
    const s = Math.sqrt((2 * d + 1) / 2);
    P[d] *= s; D1[d] *= s; D2[d] *= s;
  }
}

// Diagonalize the symmetric matrix A (n-by-n, row-major Float64Array) by cyclic Jacobi rotations.
// Returns eigenvalues in increasing order and eigenvectors as columns of vectors (row-major).
function jacobiEigen(A, n) {
  const V = new Float64Array(n * n);
  for (let i = 0; i < n; i++) V[i * n + i] = 1;
  for (let sweep = 0; sweep < SOLVER.jacobiSweeps; sweep++) {
    let off = 0, diag = 0;
    for (let i = 0; i < n; i++) { diag += A[i * n + i] * A[i * n + i]; for (let j = i + 1; j < n; j++) off += A[i * n + j] * A[i * n + j]; }
    if (off < SOLVER.jacobiTolerance * diag) break;
    for (let p = 0; p < n - 1; p++) {
      for (let q = p + 1; q < n; q++) {
        const apq = A[p * n + q];
        if (Math.abs(apq) < 1e-300) continue;
        const theta = (A[q * n + q] - A[p * n + p]) / (2 * apq);
        const t = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
        const c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (let k = 0; k < n; k++) {
          const akp = A[k * n + p], akq = A[k * n + q];
          A[k * n + p] = c * akp - s * akq; A[k * n + q] = s * akp + c * akq;
        }
        for (let k = 0; k < n; k++) {
          const apk = A[p * n + k], aqk = A[q * n + k];
          A[p * n + k] = c * apk - s * aqk; A[q * n + k] = s * apk + c * aqk;
        }
        for (let k = 0; k < n; k++) {
          const vkp = V[k * n + p], vkq = V[k * n + q];
          V[k * n + p] = c * vkp - s * vkq; V[k * n + q] = s * vkp + c * vkq;
        }
      }
    }
  }
  const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => A[a * n + a] - A[b * n + b]);
  const values = new Float64Array(n), vectors = new Float64Array(n * n);
  order.forEach((src, dst) => {
    values[dst] = A[src * n + src];
    for (let k = 0; k < n; k++) vectors[k * n + dst] = V[k * n + src];
  });
  return { values, vectors };
}

// Describe the outline. name: 'circle', 'ellipse', 'square', 'rectangle', 'triangle' or 'polygon'.
// aspect: shorter dimension over longer, for the ellipse and rectangle. sides: sides of the regular polygon.
// Returns kind ('ellipse' or 'polygon'), semiAxes [1, b], vertices (counterclockwise; for an
// ellipse, points along the boundary), the bounding box (center cx, cy and half extents hx, hy) and the area.
function makeShape(name, aspect, sides) {
  const shape = { name, kind: 'polygon', semiAxes: null, vertices: [] };
  if (name === 'circle' || name === 'ellipse') {
    const b = name === 'circle' ? 1 : aspect;
    shape.kind = 'ellipse'; shape.semiAxes = [1, b];
    for (let k = 0; k < SOLVER.ellipsePoints; k++) { const t = 2 * Math.PI * k / SOLVER.ellipsePoints; shape.vertices.push([Math.cos(t), b * Math.sin(t)]); }
    shape.area = Math.PI * b;
  } else {
    if (name === 'square') shape.vertices = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    else if (name === 'rectangle') shape.vertices = [[-1, -aspect], [1, -aspect], [1, aspect], [-1, aspect]];
    else {
      // Corners on the unit circle, one corner up.
      const n = name === 'triangle' ? 3 : sides;
      for (let k = 0; k < n; k++) { const t = Math.PI / 2 + 2 * Math.PI * k / n; shape.vertices.push([Math.cos(t), Math.sin(t)]); }
    }
    let area = 0; const v = shape.vertices;
    for (let k = 0; k < v.length; k++) { const w = v[(k + 1) % v.length]; area += v[k][0] * w[1] - w[0] * v[k][1]; }
    shape.area = area / 2;
  }
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of shape.vertices) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  if (shape.kind === 'ellipse') { x0 = -1; x1 = 1; y0 = -shape.semiAxes[1]; y1 = shape.semiAxes[1]; }
  shape.bbox = { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, hx: (x1 - x0) / 2, hy: (y1 - y0) / 2 };
  // Inward unit normals of the sides of a polygon.
  shape.normals = [];
  if (shape.kind === 'polygon') {
    const v = shape.vertices;
    for (let k = 0; k < v.length; k++) {
      const w = v[(k + 1) % v.length], dx = w[0] - v[k][0], dy = w[1] - v[k][1], len = Math.hypot(dx, dy);
      shape.normals.push([-dy / len, dx / len]);
    }
  }
  return shape;
}

// Edge function f, zero on the edge and positive inside, with its derivatives, at one point.
// Ellipse: f = 1 - x^2 - (y/b)^2. Polygon: f is the product over the sides of the distances
// L_k = n_k . (r - v_k) from the lines of the sides. Writes [f, fx, fy, fxx, fyy, fxy] into out.
function edgeFunction(shape, x, y, out) {
  if (shape.kind === 'ellipse') {
    const b = shape.semiAxes[1];
    out[0] = 1 - x * x - (y / b) * (y / b); out[1] = -2 * x; out[2] = -2 * y / (b * b);
    out[3] = -2; out[4] = -2 / (b * b); out[5] = 0;
    return;
  }
  let f = 1, fx = 0, fy = 0, fxx = 0, fyy = 0, fxy = 0;
  const v = shape.vertices, nrm = shape.normals;
  for (let k = 0; k < v.length; k++) {
    const nx = nrm[k][0], ny = nrm[k][1], L = nx * (x - v[k][0]) + ny * (y - v[k][1]);
    // Product rule for the running product times the linear function L; second derivatives first.
    fxx = fxx * L + 2 * fx * nx; fyy = fyy * L + 2 * fy * ny; fxy = fxy * L + fx * ny + fy * nx;
    const fxNew = fx * L + f * nx; fy = fy * L + f * ny; fx = fxNew; f = f * L;
  }
  out[0] = f; out[1] = fx; out[2] = fy; out[3] = fxx; out[4] = fyy; out[5] = fxy;
}

// Signed measure of how far a point is inside the outline: positive inside, zero on the edge.
// Polygon: the smallest distance to the line of a side. Ellipse: 1 - sqrt(x^2 + (y/b)^2).
function insideMeasure(shape, x, y) {
  if (shape.kind === 'ellipse') return 1 - Math.hypot(x, y / shape.semiAxes[1]);
  let m = Infinity; const v = shape.vertices, nrm = shape.normals;
  for (let k = 0; k < v.length; k++) m = Math.min(m, nrm[k][0] * (x - v[k][0]) + nrm[k][1] * (y - v[k][1]));
  return m;
}

// Move a point to the nearest place that is at least `inset` inside the outline.
function clampToShape(shape, x, y, inset) {
  if (shape.kind === 'ellipse') {
    const b = shape.semiAxes[1], s = Math.hypot(x, y / b), lim = Math.max(0, 1 - inset / b);
    return s > lim && s > 0 ? [x * lim / s, y * lim / s] : [x, y];
  }
  const v = shape.vertices, nrm = shape.normals;
  for (let it = 0; it < 50; it++) {
    let moved = false;
    for (let k = 0; k < v.length; k++) {
      const L = nrm[k][0] * (x - v[k][0]) + nrm[k][1] * (y - v[k][1]) - inset;
      if (L < -1e-12) { x -= L * nrm[k][0]; y -= L * nrm[k][1]; moved = true; }
    }
    if (!moved) break;
  }
  return [x, y];
}

// Points and weights that integrate polynomials of total degree `degree` over the outline.
// Polygon: triangles from the center to each side, each with Gauss-Legendre points in
// collapsed coordinates. Ellipse: Gauss-Legendre in radius, equal steps in angle.
function shapeQuadrature(shape, degree) {
  const n = Math.ceil((degree + 2) / 2), g = gaussLegendre(n), xs = [], ys = [], ws = [];
  if (shape.kind === 'ellipse') {
    const b = shape.semiAxes[1], nt = degree + 2;
    for (let i = 0; i < n; i++) {
      const r = (g.x[i] + 1) / 2, wr = g.w[i] / 2;
      for (let j = 0; j < nt; j++) { const t = 2 * Math.PI * (j + 0.5) / nt; xs.push(r * Math.cos(t)); ys.push(b * r * Math.sin(t)); ws.push(wr * r * b * 2 * Math.PI / nt); }
    }
  } else {
    const v = shape.vertices; let cx = 0, cy = 0;
    for (const p of v) { cx += p[0] / v.length; cy += p[1] / v.length; }
    for (let k = 0; k < v.length; k++) {
      const ax = v[k][0] - cx, ay = v[k][1] - cy, w2 = v[(k + 1) % v.length], bx = w2[0] - cx, by = w2[1] - cy;
      const twiceArea = Math.abs(ax * by - ay * bx);
      for (let i = 0; i < n; i++) {
        const u = (g.x[i] + 1) / 2, wu = g.w[i] / 2;
        for (let j = 0; j < n; j++) {
          const t = (g.x[j] + 1) / 2, wt = g.w[j] / 2;
          xs.push(cx + u * ((1 - t) * ax + t * bx)); ys.push(cy + u * ((1 - t) * ay + t * by)); ws.push(wu * wt * u * twiceArea);
        }
      }
    }
  }
  return { x: Float64Array.from(xs), y: Float64Array.from(ys), w: Float64Array.from(ws) };
}

// Evaluate every trial function at one point. Writes the values into B.v and, when
// B.xx is present, the second derivatives into B.xx, B.yy, B.xy (arrays of length nF).
function basisAt(setup, x, y, B) {
  const { shape, edge, N, degX, degY, nF, work } = setup, bb = shape.bbox;
  legendreAt(N, (x - bb.cx) / bb.hx, work.Px, work.Dx, work.D2x);
  legendreAt(N, (y - bb.cy) / bb.hy, work.Py, work.Dy, work.D2y);
  const sx = 1 / bb.hx, sy = 1 / bb.hy;
  let g = 1, gx = 0, gy = 0, gxx = 0, gyy = 0, gxy = 0;
  if (edge !== 'free') {
    const e = work.edge; edgeFunction(shape, x, y, e);
    if (edge === 'supported') { g = e[0]; gx = e[1]; gy = e[2]; gxx = e[3]; gyy = e[4]; gxy = e[5]; }
    else {
      // Clamped edge: g = f^2 and its derivatives.
      g = e[0] * e[0]; gx = 2 * e[0] * e[1]; gy = 2 * e[0] * e[2];
      gxx = 2 * (e[1] * e[1] + e[0] * e[3]); gyy = 2 * (e[2] * e[2] + e[0] * e[4]); gxy = 2 * (e[1] * e[2] + e[0] * e[5]);
    }
  }
  const second = !!B.xx;
  for (let a = 0; a < nF; a++) {
    const i = degX[a], j = degY[a], m = work.Px[i] * work.Py[j];
    B.v[a] = g * m;
    if (second) {
      const mx = work.Dx[i] * work.Py[j] * sx, my = work.Px[i] * work.Dy[j] * sy;
      const mxx = work.D2x[i] * work.Py[j] * sx * sx, myy = work.Px[i] * work.D2y[j] * sy * sy, mxy = work.Dx[i] * work.Dy[j] * sx * sy;
      // Product rule for psi = g m.
      B.xx[a] = gxx * m + 2 * gx * mx + g * mxx;
      B.yy[a] = gyy * m + 2 * gy * my + g * myy;
      B.xy[a] = gxy * m + gx * my + gy * mx + g * mxy;
    }
  }
}

// Solve for the modes of a plate.
// Inputs: shape (makeShape), edge ('free', 'supported' or 'clamped'), N (highest total degree
// of the Legendre part of the trial functions), nu (Poisson ratio).
// Returns the setup fields plus Lambda (increasing, length nM), coefficients (row-major
// nF-by-nM; column k holds the weights of the trial functions in solution k, scaled so that
// the integral of the squared mode over the plate is 1), rigidCount and the number of
// integration points.
function solvePlate(shape, edge, N, nu) {
  const degX = [], degY = [];
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N - i; j++) { degX.push(i); degY.push(j); }
  const nF = degX.length, mk = () => new Float64Array(N + 1);
  const setup = { shape, edge, N, degX, degY, nF, work: { Px: mk(), Dx: mk(), D2x: mk(), Py: mk(), Dy: mk(), D2y: mk(), edge: new Float64Array(6) } };
  // Degree of the edge factor g, then of the products that are integrated.
  const fDegree = shape.kind === 'ellipse' ? 2 : shape.vertices.length;
  const gDegree = edge === 'free' ? 0 : (edge === 'supported' ? fDegree : 2 * fDegree);
  const quad = shapeQuadrature(shape, 2 * (N + gDegree));
  const K = new Float64Array(nF * nF), M = new Float64Array(nF * nF);
  const B = { v: new Float64Array(nF), xx: new Float64Array(nF), yy: new Float64Array(nF), xy: new Float64Array(nF) };
  const lap = new Float64Array(nF), c = 1 - nu;
  for (let q = 0; q < quad.w.length; q++) {
    basisAt(setup, quad.x[q], quad.y[q], B);
    const w = quad.w[q];
    for (let a = 0; a < nF; a++) lap[a] = B.xx[a] + B.yy[a];
    for (let a = 0; a < nF; a++) {
      // Bending energy: (u_xx + u_yy)(v_xx + v_yy) - (1 - nu)[u_xx v_yy + u_yy v_xx - 2 u_xy v_xy].
      const la = w * lap[a], xa = w * c * B.xx[a], ya = w * c * B.yy[a], ta = 2 * w * c * B.xy[a], va = w * B.v[a], row = a * nF;
      for (let b = a; b < nF; b++) {
        K[row + b] += la * lap[b] - xa * B.yy[b] - ya * B.xx[b] + ta * B.xy[b];
        M[row + b] += va * B.v[b];
      }
    }
  }
  for (let a = 0; a < nF; a++) for (let b = a + 1; b < nF; b++) { K[b * nF + a] = K[a * nF + b]; M[b * nF + a] = M[a * nF + b]; }
  // Reduce to an ordinary eigenproblem: with M = U S U', T = U S^(-1/2) gives T' M T = 1.
  const me = jacobiEigen(M, nF), sMax = me.values[nF - 1];
  const keep = []; for (let k = 0; k < nF; k++) if (me.values[k] > SOLVER.massTolerance * sMax) keep.push(k);
  const nM = keep.length, T = new Float64Array(nF * nM);
  keep.forEach((src, dst) => { const s = 1 / Math.sqrt(me.values[src]); for (let a = 0; a < nF; a++) T[a * nM + dst] = me.vectors[a * nF + src] * s; });
  // A = T' K T.
  const KT = new Float64Array(nF * nM), A = new Float64Array(nM * nM);
  for (let a = 0; a < nF; a++) for (let b = 0; b < nF; b++) { const kab = K[a * nF + b]; if (kab !== 0) for (let m = 0; m < nM; m++) KT[a * nM + m] += kab * T[b * nM + m]; }
  for (let a = 0; a < nF; a++) for (let l = 0; l < nM; l++) { const tal = T[a * nM + l]; for (let m = 0; m < nM; m++) A[l * nM + m] += tal * KT[a * nM + m]; }
  for (let l = 0; l < nM; l++) for (let m = l + 1; m < nM; m++) { const s = (A[l * nM + m] + A[m * nM + l]) / 2; A[l * nM + m] = s; A[m * nM + l] = s; }
  const eig = jacobiEigen(A, nM);
  // Weights of the original trial functions: C = T V.
  const C = new Float64Array(nF * nM);
  for (let a = 0; a < nF; a++) for (let l = 0; l < nM; l++) { const tal = T[a * nM + l]; for (let m = 0; m < nM; m++) C[a * nM + m] += tal * eig.vectors[l * nM + m]; }
  let rigidCount = 0;
  for (let n = 0; n < nM; n++) { if (eig.values[n] < SOLVER.rigidTolerance) rigidCount++; if (eig.values[n] < 0) eig.values[n] = 0; }
  return Object.assign(setup, { nM, Lambda: eig.values, coefficients: C, rigidCount, quadraturePoints: quad.w.length });
}

// Evaluate the first `count` solutions on a G-by-G grid covering the square -1..1.
// Returns shapes[n] = Float32Array(G*G) (row 0 at y = +1) and inside (Uint8Array, 1 on the plate).
function evaluateOnGrid(modes, G, count) {
  const { shape, edge, N, degX, degY, nF, nM, coefficients } = modes, bb = shape.bbox;
  const Px = [], Py = [], tmp1 = new Float64Array(N + 1), tmp2 = new Float64Array(N + 1);
  const coord = p => -1 + 2 * (p + 0.5) / G;
  for (let p = 0; p < G; p++) {
    const a = new Float64Array(N + 1), b = new Float64Array(N + 1);
    legendreAt(N, (coord(p) - bb.cx) / bb.hx, a, tmp1, tmp2); Px.push(a);
    legendreAt(N, (coord(p) - bb.cy) / bb.hy, b, tmp1, tmp2); Py.push(b);
  }
  // Edge factor g and the mask of points on the plate.
  const gGrid = new Float64Array(G * G), inside = new Uint8Array(G * G), e = new Float64Array(6);
  for (let r = 0; r < G; r++) for (let c = 0; c < G; c++) {
    const x = coord(c), y = coord(G - 1 - r), m = insideMeasure(shape, x, y);
    inside[r * G + c] = m >= 0 ? 1 : 0;
    if (m < -3 / G) { gGrid[r * G + c] = 0; continue; }   // well outside: not drawn
    if (edge === 'free') gGrid[r * G + c] = 1;
    else { edgeFunction(shape, x, y, e); gGrid[r * G + c] = edge === 'supported' ? e[0] : e[0] * e[0]; }
  }
  const shapes = [], Cm = new Float64Array((N + 1) * (N + 1)), T = new Float64Array((N + 1) * G);
  for (let n = 0; n < count; n++) {
    Cm.fill(0);
    for (let a = 0; a < nF; a++) Cm[degX[a] * (N + 1) + degY[a]] = coefficients[a * nM + n];
    // T[i][row] = sum_j C[i][j] p_j(eta_row).
    for (let i = 0; i <= N; i++) for (let r = 0; r < G; r++) {
      let s = 0; const py = Py[G - 1 - r];
      for (let j = 0; j <= N - i; j++) s += Cm[i * (N + 1) + j] * py[j];
      T[i * G + r] = s;
    }
    const out = new Float32Array(G * G);
    for (let r = 0; r < G; r++) for (let c = 0; c < G; c++) {
      const gv = gGrid[r * G + c]; if (gv === 0) continue;
      let s = 0; const px = Px[c];
      for (let i = 0; i <= N; i++) s += px[i] * T[i * G + r];
      out[r * G + c] = gv * s;
    }
    shapes.push(out);
  }
  return { shapes, inside };
}

// Evaluate every solution at one point (x, y); returns Float64Array of length nM.
function modesAtPoint(modes, x, y) {
  const B = { v: new Float64Array(modes.nF) }, out = new Float64Array(modes.nM), nM = modes.nM;
  basisAt(modes, x, y, B);
  for (let a = 0; a < modes.nF; a++) { const v = B.v[a]; if (v !== 0) for (let n = 0; n < nM; n++) out[n] += v * modes.coefficients[a * nM + n]; }
  return out;
}

// Complex amplitude of every solution under a unit sinusoidal point force:
// a_n = phi_n(r_d) / (Lambda_n - Lambda_d + 2 i zeta sqrt(Lambda_n Lambda_d)).
function drivenAmplitudes(modes, atDrive, LambdaDrive, zeta) {
  const nM = modes.nM, re = new Float64Array(nM), im = new Float64Array(nM);
  for (let n = 0; n < nM; n++) {
    const dr = modes.Lambda[n] - LambdaDrive, di = 2 * zeta * Math.sqrt(modes.Lambda[n] * LambdaDrive);
    const den = dr * dr + di * di;
    re[n] = atDrive[n] * dr / den; im[n] = -atDrive[n] * di / den;
  }
  return { re, im };
}

if (typeof module !== 'undefined') module.exports = { SOLVER, gaussLegendre, legendreAt, jacobiEigen, makeShape, edgeFunction, insideMeasure, clampToShape, shapeQuadrature, basisAt, solvePlate, evaluateOnGrid, modesAtPoint, drivenAmplitudes };
