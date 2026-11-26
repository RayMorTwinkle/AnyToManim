// The three illustrative beats use successive odd-harmonic partial sums.
const scores = [
  { formula: "sin(x)", line: "先画出一条正弦曲线，留意波峰的位置。" },
  { formula: "sin(x) + sin(3x)/3", line: "保留基频，叠上三次谐波，波顶开始变平。" },
  { formula: "sin(x) + sin(3x)/3 + sin(5x)/5", line: "再加上五次谐波，同一条曲线更接近方波。" },
];
const canvas = document.querySelector("#wave");
const ctx = canvas.getContext("2d");
const steps = [...document.querySelectorAll("[data-beat]")];
const motion = document.querySelector("#motion");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let beat = 0, phase = .35, width = 0, height = 0;
let paused = reduced.matches, visible = true, previous = null, animation = 0;

function amplitude(x) {
  let value = Math.sin(x);
  for (let term = 1; term <= beat; term += 1) {
    const harmonic = 2 * term + 1;
    value += Math.sin(harmonic * x) / harmonic;
  }
  return value;
}

function draw() {
  if (!ctx || !width || !height) return;
  ctx.clearRect(0, 0, width, height);
  const plotHeight = height - 35;
  const ox = width * .085, oy = 35 + plotHeight * .57;
  const span = width * .7, depth = width * .158, lift = plotHeight * .24;
  const project = (u, v, a) => [
    ox + u * span + v * depth,
    oy + u * plotHeight * .22 - v * plotHeight * .27 - a * lift,
  ];
  function stroke(points, color, lineWidth = 1) {
    ctx.beginPath();
    for (const [i, [x, y]] of points.entries()) {
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.lineWidth = lineWidth;
    ctx.strokeStyle = color;
    ctx.stroke();
  }

  // The floor stays fixed as the harmonics change, giving the eye a reference.
  for (let i = -2; i <= 13; i++) {
    stroke([project(i/12, -.34, -.80), project(i/12, 1.19, -.80)], "#33414d");
  }
  for (let i = -3; i <= 9; i++) {
    stroke([project(-.16, i/8, -.80), project(1.09, i/8, -.80)], "#2b3944");
  }
  function sample(u, v) {
    return project(u, v, amplitude(u * Math.PI * 2.88 - v * .86 + phase));
  }
  const curve = v => Array.from({length: 143}, (_, i) => sample(i / 142, v));
  for (let i = 30; i >= 0; i--) {
    const v = i / 30;
    let color = 'rgba(115,209,204,' + (.26 + (1 - v) * .32) + ')';
    if (i === 30) color = "#a6d8ed";
    stroke(curve(v), color, i === 30 ? 1.65 : 1);
  }
  for (let i = 0; i <= 70; i++) {
    const u = i / 70;
    stroke(Array.from({length: 18}, (_, j) => sample(u, j / 17)), "rgba(108,206,205,.21)");
  }
  ctx.shadowColor = "#6fffe6"; ctx.shadowBlur = 8;
  stroke(curve(0), "#b5ffea", 2.1);
  ctx.shadowBlur = 0;
  const marker = sample(.64, 0);
  ctx.fillStyle = "#ffd6a0";
  ctx.beginPath(); ctx.arc(...marker, 4.2, 0, Math.PI * 2); ctx.fill();
  stroke([marker, [marker[0], marker[1] - 18], [marker[0] + 24, marker[1] - 18]], "#e2bf96");
}

function runFrame(now) {
  if (previous === null || now - previous >= 1000 / 30) {
    if (previous !== null) phase += Math.min(now - previous, 90) * .00028;
    previous = now;
    draw();
  }
  animation = requestAnimationFrame(runFrame);
}
function schedule() {
  cancelAnimationFrame(animation);
  previous = null;
  if (visible && !document.hidden && !paused && ctx) animation = requestAnimationFrame(runFrame);
  else draw();
}
function updateMotion() {
  motion.dataset.paused = String(paused);
  const action = paused ? "播放波形动画" : "暂停波形动画";
  motion.setAttribute("aria-label", action);
  motion.title = action;
  schedule();
}
motion.addEventListener("click", () => {
  paused = !paused;
  updateMotion();
});
reduced.addEventListener("change", () => {
  paused = reduced.matches;
  updateMotion();
});
steps.forEach((button, index) => {
  button.addEventListener("click", () => {
    beat = index;
    steps.forEach((item, position) => item.setAttribute("aria-pressed", String(position === index)));
    document.querySelector("#equation").textContent = scores[index].formula;
    document.querySelector("#narration").textContent = scores[index].line;
    document.querySelector("#beat-id").textContent = "b0" + (index + 1);
    draw();
  });
});
new ResizeObserver(() => {
  const rect = canvas.getBoundingClientRect();
  width = rect.width; height = rect.height;
  const scale = Math.min(devicePixelRatio || 1, 2);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  if (ctx) ctx.setTransform(scale, 0, 0, scale, 0, 0);
  draw();
}).observe(canvas);
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  schedule();
}).observe(canvas);
document.addEventListener("visibilitychange", schedule);
updateMotion();
