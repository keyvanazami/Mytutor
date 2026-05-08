export function init(container) {
  const width = 480;
  const height = 320;
  container.style.position = 'relative';
  container.style.width = `${width}px`;
  container.style.height = `${height}px`;
  container.style.overflow = 'hidden';
  container.style.backgroundColor = '#1a1a1a';
  container.style.fontFamily = 'sans-serif';
  container.style.userSelect = 'none';

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.style.width = '100%';
  svg.style.height = '100%';
  container.appendChild(svg);

  const blocks = [];
  const numBlocks = 6;
  const blockWidth = 60;
  const blockHeight = 30;
  let frameId = null;
  let hovered = -1;

  for (let i = 0; i < numBlocks; i++) {
    const x = 50 + i * 65;
    const y = 145;
    const group = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    
    const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    rect.setAttribute('x', x);
    rect.setAttribute('y', y);
    rect.setAttribute('width', blockWidth);
    rect.setAttribute('height', blockHeight);
    rect.setAttribute('fill', '#333');
    rect.setAttribute('stroke', '#666');
    rect.setAttribute('rx', '4');
    
    const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    text.setAttribute('x', x + blockWidth / 2);
    text.setAttribute('y', y + blockHeight / 2 + 5);
    text.setAttribute('text-anchor', 'middle');
    text.setAttribute('fill', '#fff');
    text.setAttribute('font-size', '10px');
    text.textContent = `Block ${i + 1}`;
    
    group.appendChild(rect);
    group.appendChild(text);
    svg.appendChild(group);
    
    group.addEventListener('mouseenter', () => hovered = i);
    group.addEventListener('mouseleave', () => hovered = -1);
    blocks.push({ group, rect, x, y });
  }

  const token = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  token.setAttribute('r', '8');
  token.setAttribute('fill', '#ffcc00');
  svg.appendChild(token);

  let progress = 0;
  function animate(t) {
    progress = (progress + 0.005) % 1;
    
    blocks.forEach((b, i) => {
      const isHovered = hovered === i;
      b.rect.setAttribute('fill', isHovered ? '#555' : '#333');
      b.rect.setAttribute('stroke', isHovered ? '#ffcc00' : '#666');
    });

    const pathX = 50 + (progress * 390);
    const pathY = 160 + Math.sin(progress * 20) * 40;
    
    token.setAttribute('cx', pathX);
    token.setAttribute('cy', pathY);

    const info = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    info.setAttribute('x', '240');
    info.setAttribute('y', '300');
    info.setAttribute('fill', '#888');
    info.setAttribute('text-anchor', 'middle');
    info.setAttribute('font-size', '12px');
    info.textContent = hovered > -1 ? `Block ${hovered+1}: Multi-head Attention + LayerNorm + Feed Forward` : "Hover over blocks to see architecture details";
    
    while(svg.childNodes.length > numBlocks + 2) svg.removeChild(svg.firstChild);
    svg.appendChild(info);

    frameId = requestAnimationFrame(animate);
  }

  frameId = requestAnimationFrame(animate);

  return () => {
    cancelAnimationFrame(frameId);
    container.innerHTML = '';
  };
}