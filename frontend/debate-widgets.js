// Pre-baked debate widgets. The model calls presentInteractiveQuestion
// with a widget_kind from this registry and the matching params; the
// frontend renders it and reports the learner's interaction back via
// opts.onAnswer(payload).
//
// Every widget exports the same shape: function init(container, opts) ->
// cleanup. opts = { params, onAnswer, questionText }. The widget MUST:
//   - render the question text at the top
//   - render a clear "Submit" affordance
//   - call onAnswer(payload) exactly once, then visually lock itself
//   - return a cleanup function that removes listeners + clears DOM

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style" && typeof v === "object") Object.assign(node.style, v);
    else if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of [].concat(children)) {
    if (c == null) continue;
    node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  }
  return node;
}

function svg(tag, attrs = {}) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

function makeQuestionHeader(questionText) {
  return el("div", {
    text: questionText || "",
    style: {
      fontWeight: "600",
      fontSize: "15px",
      marginBottom: "12px",
      lineHeight: "1.4",
    },
  });
}

function makeSubmitButton(label = "Submit") {
  const btn = el("button", {
    text: label,
    style: {
      marginTop: "12px",
      padding: "8px 16px",
      background: "#6d28d9",
      color: "#fff",
      border: "none",
      borderRadius: "4px",
      fontWeight: "600",
      cursor: "pointer",
    },
  });
  return btn;
}

function lockWidget(root, label = "Answer submitted") {
  root.style.opacity = "0.55";
  root.style.pointerEvents = "none";
  const tag = el("div", {
    text: label,
    style: {
      marginTop: "8px",
      fontSize: "13px",
      color: "#6d28d9",
      fontWeight: "600",
    },
  });
  root.appendChild(tag);
}

// ---------- confidenceSlider ----------
// params: { min: number, max: number, leftLabel: string, rightLabel: string, initialValue?: number, unit?: string }

function confidenceSlider(container, { params = {}, onAnswer, questionText }) {
  const min = Number.isFinite(params.min) ? params.min : 0;
  const max = Number.isFinite(params.max) ? params.max : 100;
  const initial = Number.isFinite(params.initialValue) ? params.initialValue : Math.round((min + max) / 2);
  const unit = params.unit || "";

  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "6px" } });
  root.appendChild(makeQuestionHeader(questionText));
  const labelRow = el("div", {
    style: { display: "flex", justifyContent: "space-between", fontSize: "12px", color: "#475569" },
  }, [
    el("span", { text: params.leftLabel || `${min}${unit}` }),
    el("span", { text: params.rightLabel || `${max}${unit}` }),
  ]);
  root.appendChild(labelRow);

  const slider = el("input", {
    type: "range",
    min: String(min),
    max: String(max),
    step: String(params.step || 1),
    value: String(initial),
    style: { width: "100%" },
  });
  const readout = el("div", {
    text: `${initial}${unit}`,
    style: { fontSize: "20px", fontWeight: "600", textAlign: "center", marginTop: "4px" },
  });
  slider.addEventListener("input", () => {
    readout.textContent = `${slider.value}${unit}`;
  });
  root.appendChild(slider);
  root.appendChild(readout);

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    onAnswer({ value: Number(slider.value), unit });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => { container.innerHTML = ""; };
}

// ---------- agreeDisagree ----------
// params: { statement: string }

function agreeDisagree(container, { params = {}, onAnswer, questionText }) {
  const choices = [
    { key: "strongly_disagree", label: "Strongly disagree" },
    { key: "disagree", label: "Disagree" },
    { key: "neutral", label: "Neutral" },
    { key: "agree", label: "Agree" },
    { key: "strongly_agree", label: "Strongly agree" },
  ];

  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "10px" } });
  root.appendChild(makeQuestionHeader(questionText));
  if (params.statement) {
    root.appendChild(el("div", {
      text: `"${params.statement}"`,
      style: { fontStyle: "italic", padding: "8px 12px", background: "#f1f5f9", borderRadius: "4px", fontSize: "14px" },
    }));
  }

  let selected = null;
  const row = el("div", { style: { display: "flex", gap: "6px", justifyContent: "space-between" } });
  const buttons = [];
  for (const c of choices) {
    const btn = el("button", {
      text: c.label,
      style: {
        flex: "1", padding: "8px 4px", fontSize: "12px",
        border: "1px solid #cbd5e1", background: "#fff", borderRadius: "4px", cursor: "pointer",
      },
    });
    btn.addEventListener("click", () => {
      selected = c;
      for (const b of buttons) {
        b.style.background = "#fff";
        b.style.color = "inherit";
        b.style.borderColor = "#cbd5e1";
      }
      btn.style.background = "#6d28d9";
      btn.style.color = "#fff";
      btn.style.borderColor = "#6d28d9";
    });
    buttons.push(btn);
    row.appendChild(btn);
  }
  root.appendChild(row);

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    if (!selected) return;
    onAnswer({ choice: selected.key, label: selected.label });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => { container.innerHTML = ""; };
}

// ---------- singleChoice ----------
// params: { choices: string[] }

function singleChoice(container, { params = {}, onAnswer, questionText }) {
  const choices = Array.isArray(params.choices) ? params.choices : [];
  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } });
  root.appendChild(makeQuestionHeader(questionText));

  let selectedIdx = -1;
  const buttons = [];
  choices.forEach((c, i) => {
    const btn = el("button", {
      text: c,
      style: {
        padding: "10px 12px", fontSize: "14px",
        border: "1px solid #cbd5e1", background: "#fff", borderRadius: "4px",
        cursor: "pointer", textAlign: "left",
      },
    });
    btn.addEventListener("click", () => {
      selectedIdx = i;
      for (const b of buttons) {
        b.style.background = "#fff";
        b.style.borderColor = "#cbd5e1";
        b.style.color = "inherit";
      }
      btn.style.background = "#6d28d9";
      btn.style.color = "#fff";
      btn.style.borderColor = "#6d28d9";
    });
    buttons.push(btn);
    root.appendChild(btn);
  });

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    if (selectedIdx < 0) return;
    onAnswer({ choice: choices[selectedIdx], index: selectedIdx });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => { container.innerHTML = ""; };
}

// ---------- multiSelect ----------
// params: { choices: string[], minSelect?: number, maxSelect?: number }

function multiSelect(container, { params = {}, onAnswer, questionText }) {
  const choices = Array.isArray(params.choices) ? params.choices : [];
  const minSel = Number.isFinite(params.minSelect) ? params.minSelect : 1;
  const maxSel = Number.isFinite(params.maxSelect) ? params.maxSelect : choices.length;

  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } });
  root.appendChild(makeQuestionHeader(questionText));
  if (minSel > 1 || maxSel < choices.length) {
    root.appendChild(el("div", {
      text: `Select ${minSel === maxSel ? `exactly ${minSel}` : `${minSel}–${maxSel}`}.`,
      style: { fontSize: "12px", color: "#64748b" },
    }));
  }

  const selected = new Set();
  const buttons = [];
  choices.forEach((c, i) => {
    const btn = el("button", {
      style: {
        padding: "10px 12px", fontSize: "14px",
        border: "1px solid #cbd5e1", background: "#fff", borderRadius: "4px",
        cursor: "pointer", textAlign: "left",
      },
    }, [
      el("span", { text: "☐ ", style: { marginRight: "6px", fontSize: "16px" } }),
      el("span", { text: c }),
    ]);
    btn.addEventListener("click", () => {
      if (selected.has(i)) {
        selected.delete(i);
        btn.firstChild.textContent = "☐ ";
        btn.style.background = "#fff";
        btn.style.borderColor = "#cbd5e1";
        btn.style.color = "inherit";
      } else {
        if (selected.size >= maxSel) return;
        selected.add(i);
        btn.firstChild.textContent = "☑ ";
        btn.style.background = "#ede9fe";
        btn.style.borderColor = "#6d28d9";
        btn.style.color = "#1e1b4b";
      }
    });
    buttons.push(btn);
    root.appendChild(btn);
  });

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    if (selected.size < minSel) return;
    const indices = [...selected].sort((a, b) => a - b);
    onAnswer({ selected: indices.map((i) => choices[i]), indices });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => { container.innerHTML = ""; };
}

// ---------- rankList ----------
// params: { items: string[] }

function rankList(container, { params = {}, onAnswer, questionText }) {
  const items = Array.isArray(params.items) ? [...params.items] : [];

  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } });
  root.appendChild(makeQuestionHeader(questionText));
  root.appendChild(el("div", {
    text: "Use ↑ / ↓ to reorder. Top = most, bottom = least.",
    style: { fontSize: "12px", color: "#64748b" },
  }));

  const listEl = el("ol", {
    style: { listStyle: "none", padding: "0", margin: "0", display: "flex", flexDirection: "column", gap: "4px" },
  });

  function rerender() {
    listEl.innerHTML = "";
    items.forEach((item, i) => {
      const row = el("li", {
        style: {
          display: "flex", alignItems: "center", gap: "8px",
          padding: "8px 10px", background: "#f8fafc",
          border: "1px solid #e2e8f0", borderRadius: "4px",
        },
      });
      const rank = el("span", {
        text: String(i + 1),
        style: {
          width: "20px", height: "20px", borderRadius: "50%",
          background: "#6d28d9", color: "#fff", textAlign: "center",
          fontSize: "12px", fontWeight: "600", lineHeight: "20px",
        },
      });
      const label = el("span", { text: item, style: { flex: "1", fontSize: "14px" } });
      const upBtn = el("button", {
        text: "↑",
        disabled: i === 0 ? "true" : null,
        style: { padding: "2px 8px", cursor: i === 0 ? "default" : "pointer", opacity: i === 0 ? "0.3" : "1" },
      });
      const downBtn = el("button", {
        text: "↓",
        disabled: i === items.length - 1 ? "true" : null,
        style: { padding: "2px 8px", cursor: i === items.length - 1 ? "default" : "pointer", opacity: i === items.length - 1 ? "0.3" : "1" },
      });
      upBtn.addEventListener("click", () => {
        if (i === 0) return;
        [items[i - 1], items[i]] = [items[i], items[i - 1]];
        rerender();
      });
      downBtn.addEventListener("click", () => {
        if (i === items.length - 1) return;
        [items[i + 1], items[i]] = [items[i], items[i + 1]];
        rerender();
      });
      row.appendChild(rank);
      row.appendChild(label);
      row.appendChild(upBtn);
      row.appendChild(downBtn);
      listEl.appendChild(row);
    });
  }
  rerender();
  root.appendChild(listEl);

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    onAnswer({ order: [...items] });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => { container.innerHTML = ""; };
}

// ---------- twoAxisScatter ----------
// params: { xLabel, yLabel, xMinLabel, xMaxLabel, yMinLabel, yMaxLabel }

function twoAxisScatter(container, { params = {}, onAnswer, questionText }) {
  const root = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px", alignItems: "stretch" } });
  root.appendChild(makeQuestionHeader(questionText));
  root.appendChild(el("div", {
    text: "Drag the marker, then submit.",
    style: { fontSize: "12px", color: "#64748b" },
  }));

  const W = 360, H = 260;
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H });
  s.style.margin = "0 auto";
  s.style.background = "#fff";
  s.style.border = "1px solid #e2e8f0";
  s.style.borderRadius = "4px";
  s.style.touchAction = "none";
  s.style.userSelect = "none";

  // Axes
  const padding = 36;
  const innerW = W - padding * 2;
  const innerH = H - padding * 2;
  const xAxis = svg("line", { x1: padding, y1: H - padding, x2: W - padding, y2: H - padding, stroke: "#94a3b8", "stroke-width": "1" });
  const yAxis = svg("line", { x1: padding, y1: padding, x2: padding, y2: H - padding, stroke: "#94a3b8", "stroke-width": "1" });
  s.appendChild(xAxis); s.appendChild(yAxis);

  function makeText(x, y, text, opts = {}) {
    const t = svg("text", { x, y, "font-size": "11", "text-anchor": opts.anchor || "middle", fill: "#475569" });
    t.textContent = text;
    return t;
  }
  s.appendChild(makeText(W / 2, H - 6, params.xLabel || "X"));
  const yLabelNode = svg("text", { x: 10, y: H / 2, "font-size": "11", "text-anchor": "middle", fill: "#475569", transform: `rotate(-90 10 ${H / 2})` });
  yLabelNode.textContent = params.yLabel || "Y";
  s.appendChild(yLabelNode);
  s.appendChild(makeText(padding, H - padding + 14, params.xMinLabel || "low", { anchor: "middle" }));
  s.appendChild(makeText(W - padding, H - padding + 14, params.xMaxLabel || "high", { anchor: "middle" }));
  s.appendChild(makeText(padding - 4, H - padding + 4, params.yMinLabel || "low", { anchor: "end" }));
  s.appendChild(makeText(padding - 4, padding + 4, params.yMaxLabel || "high", { anchor: "end" }));

  // Marker
  let nx = 0.5, ny = 0.5;
  const marker = svg("circle", { r: "10", fill: "#6d28d9", stroke: "#fff", "stroke-width": "2", cursor: "grab" });
  function updateMarker() {
    const cx = padding + nx * innerW;
    const cy = H - padding - ny * innerH;
    marker.setAttribute("cx", cx);
    marker.setAttribute("cy", cy);
  }
  updateMarker();
  s.appendChild(marker);

  let dragging = false;
  function setFromEvent(ev) {
    const rect = s.getBoundingClientRect();
    const px = (ev.clientX - rect.left) * (W / rect.width);
    const py = (ev.clientY - rect.top) * (H / rect.height);
    nx = Math.min(1, Math.max(0, (px - padding) / innerW));
    ny = Math.min(1, Math.max(0, 1 - (py - padding) / innerH));
    updateMarker();
  }
  function onDown(ev) { dragging = true; marker.setAttribute("cursor", "grabbing"); setFromEvent(ev); ev.preventDefault(); }
  function onMove(ev) { if (dragging) { setFromEvent(ev); } }
  function onUp() { dragging = false; marker.setAttribute("cursor", "grab"); }
  s.addEventListener("pointerdown", onDown);
  s.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);

  root.appendChild(s);

  const submit = makeSubmitButton();
  submit.addEventListener("click", () => {
    onAnswer({ x: Number(nx.toFixed(3)), y: Number(ny.toFixed(3)) });
    lockWidget(root);
  });
  root.appendChild(submit);

  container.appendChild(root);
  return () => {
    s.removeEventListener("pointerdown", onDown);
    s.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", onUp);
    container.innerHTML = "";
  };
}

export const DEBATE_WIDGETS = {
  confidenceSlider,
  agreeDisagree,
  singleChoice,
  multiSelect,
  rankList,
  twoAxisScatter,
};

export const DEBATE_WIDGET_KINDS = Object.keys(DEBATE_WIDGETS);
