export function init(container) {
  container.style.position = 'relative';
  container.style.width = '480px';
  container.style.height = '320px';
  container.style.background = '#f0f4f8';
  container.style.overflow = 'hidden';
  container.style.fontFamily = 'sans-serif';
  container.style.userSelect = 'none';

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 480 320');
  svg.style.width = '100%';
  svg.style.height = '100%';
  container.appendChild(svg);

  const tokens = ['The', 'cat', 'sat'];
  const state = {
    hovered: null,
    animationId: null,
    matrix: Array(3).fill(0).map(() => Array(3).fill(0.33))
  };

  const draw = () => {
    svg.innerHTML = '';
    
    // Draw grid
    tokens.forEach((t1, i) => {
      tokens.forEach((t2, j) => {
        const x = 100 + j * 80;
        const y = 80 + i * 60;
        const weight = state.matrix[i][j];
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', 60);
        rect.setAttribute('height', 40);
        rect.setAttribute('fill', `rgba(66, 133, 244, ${weight})`);
        rect.setAttribute('stroke', '#333');
        rect.onmouseenter = () => { state.hovered = {i, j}; };
        rect.onmouseleave = () => { state.hovered = null; };
        svg.appendChild(rect);
      });
      
      const label1 = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      label1.textContent = t1;
      label1.setAttribute('x', 60);
      label1.setAttribute('y', 105 + i * 60);
      label1.setAttribute('font-size', '14');
      svg.appendChild(label1);

      const label2 = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      label2.textContent = t1;
      label2.setAttribute('x', 120 + i * 80);
      label2.setAttribute('y', 60);
      label2.setAttribute('font-size', '14');
      svg.appendChild(label2);
    });

    if (state.hovered) {
      const {i, j} = state.hovered;
      const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      text.textContent = `Attention(Q${i}, K${j}) = ${state.matrix[i][j].toFixed(2)}`;
      text.setAttribute('x', 240);
      text.setAttribute('y', 280);
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('font-weight', 'bold');
      svg.appendChild(text);
    }
    
    state.animationId = requestAnimationFrame(draw);
  };

  container.onmousedown = (e) => {
    const rect = container.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const j = Math.floor((x - 100) / 80);
    const i = Math.floor((y - 80) / 60);
    if (i >= 0 && i < 3 && j >= 0 && j < 3) {
      state.matrix[i] = state.matrix[i].map(() => 0.05);
      state.matrix[i][j] = 0.9;
    }
  };

  draw();

  return () => {
    cancelAnimationFrame(state.animationId);
    container.innerHTML = '';
    container.onmousedown = null;
  };
}