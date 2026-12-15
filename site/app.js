{
// ---------- the model: odds that a back-out puts you in front of a car that can't stop in time (feet, seconds) ----------
const FPS = 5280 / 3600;
const P = { parkW: 8, laneW: 12, cut: 11, react: 1.5, decel: 15, dreact: 0.75 };
const STREET = { speed: 25, occ: 1 };            // occ: chance each space along the curb is taken; 1 = always a car beside your driveway
const CORNER = P.cut / 2 + 2;                               // your eye to the parked car's corner, along the curb
const EDGE = P.parkW - 0.5, PATH = P.parkW + 1.5, YN = P.parkW + P.laneW / 2, YF = P.parkW + 1.5 * P.laneW, MID = P.parkW + P.laneW;
const sightAt = (a, b, y = YN) => { const e = b - 9; return e >= EDGE || !isFinite(a) ? 400 : Math.min(400, a * (y - e) / (EDGE - e)); };
const ssd = mph => 1.47 * mph * P.react + 1.075 * mph * mph / P.decel;

function odds(flow) {
  // you keep creeping until you can see as far as a typical car needs to stop, plus your own reaction
  const decide = ssd(STREET.speed) + STREET.speed * FPS * P.dreact;
  const need = (a, y) => !isFinite(a) || a >= decide ? 0 : Math.max(0, (decide * EDGE - a * y) / (decide - a) + 9);
  const side = []; let left = 1;
  for (let k = 0; k < 5; k++) { side.push([CORNER + 19 * k, left * STREET.occ]); left *= 1 - STREET.occ; }
  side.push([Infinity, left]);
  const speeds = [];
  for (let i = -10; i <= 10; i++) { const z = i / 4; speeds.push([STREET.speed * (1 + 0.2 * z), Math.exp(-z * z / 2)]); }
  const wsum = speeds.reduce((s, x) => s + x[1], 0), lam = flow * 0.5 / 3600;
  let p = 0;
  for (const [aU, pU] of side) for (const [aD, pD] of side) for (const c of [1, 1.5, 2]) {
    const bDec = Math.min(20, Math.max(need(aU, YN), need(aD, YF)));
    const T = b => b <= bDec ? b / c : bDec / c + (b - bDec) / 4;
    const B = t => t * c <= bDec ? t * c : bDec + (t - bDec / c) * 4;
    const tSee = T(PATH) - P.dreact, view = tSee > 0 ? sightAt(aU, B(tSee)) : 0;
    let n = 0;
    for (const [mph, w] of speeds) {
      const v = mph * FPS;
      n += lam * (w / wsum) / v * Math.max(0, ssd(mph) - Math.max(0, view - v * P.dreact));
    }
    p += pU * pD / 3 * (1 - Math.exp(-n));
  }
  return p;
}

// ---------- the one control: each step doubles the traffic (cars an hour, both directions) ----------
const FLOWS = [[15, 'Every 4 minutes'], [30, 'Every 2 minutes'], [60, 'Every minute'], [120, 'Every 30 seconds'], [240, 'Every 15 seconds']];
const $ = s => document.querySelector(s);
// Google Analytics events, prefixed like the other tools' (speeds_ ...) so they filter apart in the shared property
const track = (name, params) => { if (typeof gtag === 'function') gtag('event', 'backing_out_' + name, params || {}); };
const oneIn = p => { const n = 1 / p, m = n < 100 ? 1 : 10; return `1 in ${Math.round(n / m) * m}`; };

// ---------- the street, from above: your bumper at the edge of the lane, traffic going by ----------
const svg = $('#dia'), B = PATH, EYE = B - 9, SEE = sightAt(CORNER, B), STOP = ssd(STREET.speed), V = STREET.speed * FPS;
const xAt = y => CORNER * (y - EYE) / (EDGE - EYE);         // the sight line past the parked car's corner
const rect = (x, y, w, h, f, ex = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}" ${ex}/>`;
const poly = (pts, f, o) => `<polygon points="${pts.map(p => p.join()).join(' ')}" fill="${f}" fill-opacity="${o}"/>`;
const GLASS = '#17181a';
const carX = (x, y, f) => rect(x, y - 3.2, 15.5, 6.4, f, 'rx="1.3" class="body"')   // a car along the street, front at x, facing left
  + rect(x + 4, y - 2.5, 2.4, 5, GLASS, 'rx="0.5" fill-opacity="0.75"') + rect(x + 12, y - 2.4, 1.6, 4.8, GLASS, 'rx="0.4" fill-opacity="0.6"');

// Each lane is a loop of 16 evenly spaced slots; doubling the traffic doubles how many are filled, so what you see
// keeps the true proportions. Cars move at their real speed but come by SQUEEZE times as often as in life.
const SQUEEZE = 30, SLOTS = 16, GAP = V * 3600 / (240 / 2) / SQUEEZE, LOOP = GAP * SLOTS;
const rank = k => ((k & 1) << 3) | ((k & 2) << 1) | ((k & 4) >> 1) | ((k & 8) >> 3);
const jitter = k => ((k * 7) % 16 / 16 - 0.5) * 16;
let X0, X1, cars = [];
function build() {
  const narrow = svg.clientWidth < 560;
  X0 = narrow ? -13 : -24; X1 = narrow ? 88 : 118;
  const W = X1 - X0, Y0 = -9, Y1 = MID + P.laneW + 0.5, px = W / (svg.clientWidth || 350);
  svg.setAttribute('viewBox', `${X0} ${Y0} ${W} ${Y1 - Y0}`);
  let g = rect(X0, Y0, W, -Y0, '#9a9d97') + rect(-P.cut / 2, Y0, P.cut, -Y0, '#bdb9af') + rect(X0, 0, W, Y1, '#3a3d41')
    + rect(X0, -0.2, W, 0.4, '#d6d2c8') + rect(-P.cut / 2, -0.2, P.cut, 0.4, '#bdb9af')
    + rect(X0, MID - 0.5, W, 0.3, 'var(--lane)') + rect(X0, MID + 0.2, W, 0.3, 'var(--lane)');
  g += poly([[0, EYE], [xAt(MID - 0.5), MID - 0.5], [0, MID - 0.5]], 'var(--lane)', 0.45);
  g += poly([[xAt(P.parkW), P.parkW], [xAt(MID - 0.5), MID - 0.5], [STOP, MID - 0.5], [STOP, P.parkW]], 'var(--curb)', 0.28);
  for (let x = CORNER; x < X1; x += 19) g += carX(x, 4, '#7d8792');
  for (let x = -CORNER - 16; x > X0 - 16; x -= 19) g += carX(x, 4, '#7d8792');
  g += '<g id="traffic"></g>';
  g += rect(-3.2, B - 15.5, 6.4, 15.5, 'var(--lane)', 'rx="1.3"') + rect(-2.5, B - 4, 5, 1.7, GLASS, 'rx="0.4" fill-opacity="0.6"') + rect(-2.5, B - 12, 5, 2.4, GLASS, 'rx="0.5" fill-opacity="0.75"');
  g += `<text x="${(P.cut / 2 + X1) / 2}" y="-3" text-anchor="middle" fill="#17181a" font-size="${14 * px * Math.min(1, svg.clientWidth / 330)}" font-weight="600" font-family="IBM Plex Sans,system-ui,sans-serif">Red: you can’t see them, they can’t stop</text>`;
  svg.innerHTML = g;
  const tr = svg.querySelector('#traffic');
  cars = [];
  for (const lane of ['near', 'far']) for (let k = 0; k < SLOTS; k++) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    el.setAttribute('class', 'car');
    el.innerHTML = carX(0, 0, '#f3f2ee');
    tr.append(el);
    cars.push({ el, body: el.querySelector('.body'), lane, k, at: k * GAP + jitter(k) + (lane === 'near' ? 70 : LOOP / 32) });
  }
}

let level = 2, t = 0;
const wrap = x => ((x + 60) % LOOP + LOOP) % LOOP - 60;
function draw() {
  for (const c of cars) {
    const on = rank(c.k) < 2 ** level;
    c.el.style.opacity = on ? 1 : 0;
    const x = c.lane === 'near' ? wrap(c.at - V * t) : wrap(c.at + V * t);
    c.el.setAttribute('transform', c.lane === 'near' ? `translate(${x.toFixed(2)} ${YN})` : `translate(${x.toFixed(2)} ${YF}) scale(-1 1)`);
    const red = c.lane === 'near' && x > SEE && x < STOP;
    if (c.red !== red) { c.red = red; c.body.setAttribute('fill', red ? 'var(--curb)' : '#f3f2ee'); }
  }
}
function show() {
  const [flow, words] = FLOWS[level];
  $('#odds b').textContent = oneIn(odds(flow));
  $('#ctl output').textContent = words;
  $('#flow').setAttribute('aria-valuetext', words);
  draw();
}

// ---------- playback ----------
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let playing = !still, onScreen = true, raf = 0, last = null;
function tick(now) {
  raf = 0;
  if (!playing || !onScreen) { last = null; return; }
  if (last !== null) t += Math.min(0.05, (now - last) / 1000);
  last = now;
  draw();
  raf = requestAnimationFrame(tick);
}
const go = () => { if (!raf && playing && onScreen) raf = requestAnimationFrame(tick); };
const btn = $('#play');
btn.textContent = playing ? 'Pause' : 'Play';
btn.addEventListener('click', () => { playing = !playing; btn.textContent = playing ? 'Pause' : 'Play'; track(playing ? 'play' : 'pause'); go(); });
new IntersectionObserver(es => { onScreen = es[0].isIntersecting; go(); }).observe(svg);
let lastW = 0;
new ResizeObserver(() => { if (svg.clientWidth !== lastW) { lastW = svg.clientWidth; build(); draw(); } }).observe(svg);

$('#flow').addEventListener('input', e => { level = +e.target.value; show(); });
$('#flow').addEventListener('change', () => track('traffic', { cars_per_hour: FLOWS[level][0] }));
level = +$('#flow').value;                                  // a reload can keep the slider where it was
build(); show(); go();
$('#next').addEventListener('click', () => track('bike_islands_clicked'));
for (const d of document.querySelectorAll('details')) d.addEventListener('toggle', () => { if (d.open) track('section_opened', { section: d.id }); });
// once per visit: the button at the ending has been fully on screen for a second
let seenTimer = 0;
const ending = new IntersectionObserver(es => {
  clearTimeout(seenTimer);
  if (es[es.length - 1].isIntersecting) seenTimer = setTimeout(() => { track('ending_seen'); ending.disconnect(); }, 1000);
}, { threshold: 1 });
ending.observe($('#next'));
for (const l of document.querySelectorAll('a[href="#how"]')) l.addEventListener('click', () => { $('#how').open = true; });
}
