export function init(container) {
  const width = 480;
  const height = 320;
  const svgNS = "http://www.w3.org/2000/svg";

  container.style.position = 'relative';
  container.style.width = `${width}px`;
  container.style.height = `${height}px`;
  container.style.overflow = 'hidden';
  container.style.background = '#f0f4f8';
  container.style.cursor = 'default';
  container.style.userSelect = 'none';

  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.style.width = '100%';
  svg.style.height = '100%';
  container.appendChild(svg);

  const words = ["THE", "CAT", "SAT", "ON", "MAT"];
  let state = {
    dragIdx: -1,
    positions: words.map((_, i) => ({ x: 50 + i * 80, y: 150 })),
    time: 0,
    animFrame: null
  };

  const g = document.createElementNS(svgNS, 'g');
  svg.appendChild(g);

  const createWave = (x, y, amp) => {
    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', '#3b82f6');
    path.setAttribute('stroke-width', '2');
    return path;
  };

  const waves = words.map(() => createWave());
  waves.forEach(w => g.appendChild(w));

  const rects = words.map((w, i) => {
    const r = document.createElementNS(svgNS, 'rect');
    r.setAttribute('width', '60');
    r.setAttribute('height', '40');
    r.setAttribute('rx', '5');
    r.setAttribute('fill', '#ffffff');
    r.setAttribute('stroke', '#1e293b');
    r.style.cursor = 'grab';
    g.appendChild(r);
    
    const text = document.createElementNS(svgNS, 'text');
    text.textContent = w;
    text.setAttribute('text-anchor', 'middle');
    text.setAttribute('font-family', 'monospace');
    text.setAttribute('font-weight', 'bold');
    text.style.pointerEvents = 'none';
    g.appendChild(text);

    return { r, text };
  });

  function update() {
    state.time += 0.05;
    
    rects.forEach((obj, i) => {
      const pos = state.positions[i];
      obj.r.setAttribute('x', pos.x - 30);
      obj.r.setAttribute('y', pos.y - 20);
      obj.text.setAttribute('x', pos.x);
      obj.text.setAttribute('y', pos.y + 5);

      const pathData = [];
      for (let j = 0; j < 60; j++) {
        const dx = j - 30;
        const phase = (pos.x / 480) * Math.PI * 4;
        const y = Math.sin(dx * 0.2 + state.time + phase) * 15;
        pathData.push(`${j === 0 ? 'M' : 'L'} ${pos.x + dx} ${pos.y + 50 + y}`);
      }
      waves[i].setAttribute('d', pathData.join(' '));
    });

    state.animFrame = requestAnimationFrame(update);
  }

  const handlePointer = (e) => {
    const rect = container.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    if (e.type === 'mousedown') {
      state.dragIdx = state.positions.findIndex(p => Math.abs(p.x - x) < 40);
    } else if (e.type === 'mousemove' && state.dragIdx !== -1) {
      state.positions[state.dragIdx].x = x;
    } else if (e.type === 'mouseup') {
      state.dragIdx = -1;
    }
  };

  container.addEventListener('mousedown', handlePointer);
  window.addEventListener('mousemove', handlePointer);
  window.addEventListener('mouseup', handlePointer);

  update();

  return () => {
    cancelAnimationFrame(state.animFrame);
    container.removeEventListener('mousedown', handlePointer);
    window.removeEventListener('mousemove', handlePointer);
    window.removeEventListener('mouseup', handlePointer);
    container.innerHTML = '';
  };
}