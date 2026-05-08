export function init(container) {
  container.innerHTML = `
    <style>
      .viz-box { width: 480px; height: 320px; background: #f8f9fa; position: relative; overflow: hidden; font-family: sans-serif; cursor: crosshair; }
      .token { position: absolute; padding: 4px 8px; background: #fff; border: 1px solid #ccc; border-radius: 4px; user-select: none; transition: transform 0.2s; z-index: 10; }
      .head { position: absolute; width: 60px; height: 30px; border: 2px solid; border-radius: 4px; display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: bold; background: white; z-index: 5; }
    </style>
    <div class="viz-box">
      <svg id="lines" width="480" height="320" style="position:absolute; top:0; left:0;"></svg>
      <div id="heads-layer"></div>
      <div id="tokens-layer"></div>
      <div style="position:absolute; bottom:10px; left:10px; font-size:12px; color:#555;">Drag tokens to see attention shift. Multi-head parallel processing.</div>
    </div>
  `;

  const tokensLayer = container.querySelector('#tokens-layer');
  const headsLayer = container.querySelector('#heads-layer');
  const svg = container.querySelector('#lines');
  let frame = null;

  const tokens = [
    { text: 'The', x: 50, y: 50, vx: 0 },
    { text: 'quick', x: 150, y: 50, vx: 0 },
    { text: 'brown', x: 250, y: 50, vx: 0 },
    { text: 'fox', x: 350, y: 50, vx: 0 }
  ];

  const heads = [
    { color: '#FF6B6B', y: 150, offset: 40, label: 'Head 1' },
    { color: '#4ECDC4', y: 200, offset: 160, label: 'Head 2' },
    { color: '#FFE66D', y: 250, offset: 280, label: 'Head 3' }
  ];

  let dragged = null;

  tokens.forEach((t, i) => {
    const el = document.createElement('div');
    el.className = 'token';
    el.innerText = t.text;
    el.style.left = t.x + 'px';
    el.style.top = t.y + 'px';
    el.onmousedown = (e) => { dragged = t; };
    tokensLayer.appendChild(el);
    t.el = el;
  });

  heads.forEach(h => {
    const el = document.createElement('div');
    el.className = 'head';
    el.style.borderColor = h.color;
    el.style.color = h.color;
    el.style.top = h.y + 'px';
    el.style.left = h.offset + 'px';
    el.innerText = h.label;
    headsLayer.appendChild(el);
  });

  const onMove = (e) => {
    if (dragged) {
      const rect = container.getBoundingClientRect();
      dragged.x = e.clientX - rect.left - 20;
      dragged.y = e.clientY - rect.top - 10;
    }
  };

  const onUp = () => dragged = null;
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);

  function animate() {
    tokens.forEach(t => {
      t.el.style.left = t.x + 'px';
      t.el.style.top = t.y + 'px';
    });

    let paths = '';
    tokens.forEach((t, i) => {
      heads.forEach((h, hi) => {
        const opacity = 0.2 + (Math.sin(Date.now() / 500 + i + hi) * 0.1);
        paths += `<path d="M ${t.x + 20} ${t.y + 20} L ${h.offset + 30} ${h.y}" stroke="${h.color}" stroke-width="2" opacity="${opacity}" />`;
      });
    });
    svg.innerHTML = paths;
    frame = requestAnimationFrame(animate);
  }

  animate();

  return () => {
    cancelAnimationFrame(frame);
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
    container.innerHTML = '';
  };
}