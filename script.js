const canvas = document.querySelector('#wave');
const context = canvas.getContext('2d');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let animation;

function draw(time = 0) {
  const { width, height } = canvas.getBoundingClientRect();
  const scale = Math.min(devicePixelRatio || 1, 2);
  if (canvas.width !== Math.round(width * scale) || canvas.height !== Math.round(height * scale)) {
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
  }
  context.setTransform(scale, 0, 0, scale, 0, 0);
  context.clearRect(0, 0, width, height);
  context.strokeStyle = '#253e43';
  context.lineWidth = 1;
  context.beginPath();
  for (let x = 20; x < width; x += 26) {
    context.moveTo(x, 0);
    context.lineTo(x, height);
  }
  for (let y = height / 2 % 26; y < height; y += 26) {
    context.moveTo(0, y);
    context.lineTo(width, y);
  }
  context.stroke();

  const phase = time / 1450;
  ['#5f92fa', '#34d9dd', '#80ffce'].forEach((color, layer) => {
    context.beginPath();
    context.strokeStyle = color;
    context.globalAlpha = .45 + layer * .26;
    context.lineWidth = layer === 2 ? 2 : 1;
    context.shadowColor = color;
    context.shadowBlur = layer === 2 ? 14 : 0;
    for (let x = 0; x <= width; x += 2) {
      const position = x / width;
      const envelope = Math.sin(position * Math.PI) ** 1.7;
      const signal = Math.sin(position * 30 - phase + layer * .8)
        * (.68 + .32 * Math.sin(position * 16 + phase))
        + .24 * Math.sin(position * 77 + phase + layer);
      const y = height / 2 + signal * envelope * height * (.18 + layer * .055);
      if (x === 0) context.moveTo(x, y);
      else context.lineTo(x, y);
    }
    context.stroke();
  });
  context.globalAlpha = 1;
  context.shadowBlur = 0;
}

function animate(time) {
  draw(time);
  animation = requestAnimationFrame(animate);
}

function updateWave() {
  cancelAnimationFrame(animation);
  draw();
  if (!motion.matches) animation = requestAnimationFrame(animate);
}

if (context) {
  new ResizeObserver(() => draw()).observe(canvas);
  motion.addEventListener('change', updateWave);
  updateWave();
}
