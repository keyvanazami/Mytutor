export function init(container) {
  container.style.position = 'relative';
  container.style.width = '480px';
  container.style.height = '320px';
  container.style.overflow = 'hidden';
  container.style.backgroundColor = '#f4f4f9';
  container.style.fontFamily = 'sans-serif';

  const tokens = ['The', 'cat', 'sat', 'on', 'mat'];
  const size = tokens.length;
  const padding = 60;
  const cellSize = 50;
  const svgNS = "http://www.w3.org/2000/svg";

  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("width", "480");
  svg.setAttribute("height", "320");
  container.appendChild(svg);

  let activeIdx = -1;
  let rafId = null;

  const group = document.createElementNS(svgNS, "g");
  group.setAttribute("transform", `translate(${padding}, ${padding})`);
  svg.appendChild(group);

  const rects = [];
  for (let i = 0; i < size; i++) {
    for (let j = 0; j < size; j++) {
      const rect = document.createElementNS(svgNS, "rect");
      rect.setAttribute("x", j * cellSize);
      rect.setAttribute("y", i * cellSize);
      rect.setAttribute("width", cellSize - 2);
      rect.setAttribute("height", cellSize - 2);
      rect.setAttribute("fill", "#ddd");
      rect.setAttribute("rx", "4");
      rect.addEventListener("mouseenter", () => activeIdx = i);
      rect.addEventListener("mouseleave", () => activeIdx = -1);
      group.appendChild(rect);
      rects.push({ el: rect, r: i, c: j });
    }
  }

  const labels = tokens.map((t, i) => {
    const text = document.createElementNS(svgNS, "text");
    text.textContent = t;
    text.setAttribute("x", i * cellSize + cellSize / 2);
    text.setAttribute("y", -10);
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("font-size", "12px");
    group.appendChild(text);
    return text;
  });

  const title = document.createElementNS(svgNS, "text");
  title.textContent = "Self-Attention: Hover a row to see interaction";
  title.setAttribute("x", 240);
  title.setAttribute("y", 20);
  title.setAttribute("text-anchor", "middle");
  title.setAttribute("font-weight", "bold");
  svg.appendChild(title);

  function update() {
    rects.forEach(obj => {
      const isFocused = activeIdx === obj.r;
      const intensity = isFocused ? (obj.c === activeIdx ? 1 : 0.6) : 0.2;
      obj.el.setAttribute("fill", `rgba(76, 175, 80, ${intensity})`);
      obj.el.setAttribute("style", "transition: fill 0.2s");
    });
    rafId = requestAnimationFrame(update);
  }

  update();

  return () => {
    cancelAnimationFrame(rafId);
    container.innerHTML = '';
  };
}