// Penpot API proxies stay in this context. Only plain data crosses into the UI.
function rgb(value) {
  if (!/^#(?:[a-f0-9]{3}|[a-f0-9]{6})$/i.test(value)) {
    throw new Error("Expected a hex RGB color: " + value);
  }
  return value;
}

function gradientOf(g, node) {
  const colors = new Map();
  for (const { offset, color } of g.stops) {
    if (!Number.isFinite(offset) || offset < 0 || offset > 1) {
      throw new Error(node.name + ": invalid gradient offset.");
    }
    colors.set(offset, rgb(color));
  }
  const stops = Array.from(colors, ([offset, color]) => ({ offset, color }))
    .sort((a, b) => a.offset - b.offset);
  if (!stops.length) throw new Error(node.name + ": empty gradient.");
  if (stops[0].offset > 0) stops.unshift({ offset: 0, color: stops[0].color });
  if (stops.at(-1).offset < 1) stops.push({ offset: 1, color: stops.at(-1).color });
  if (stops.length > 20) throw new Error(node.name + ": reduce gradient to 20 stops including endpoints.");
  const dx = (g.endX - g.startX) * node.width;
  const dy = (g.endY - g.startY) * node.height;
  return { rotation: Math.atan2(dy, dx) * 180 / Math.PI, stops };
}

function layoutOf(shape) {
  const grid = shape.grid;
  const spec = grid || shape.flex;
  if (!spec) return;
  const padding = {};
  for (const side of ["top", "right", "bottom", "left"]) {
    padding[side] = spec[side + "Padding"] ?? 0;
  }
  if (grid) {
    const layout = { type: "grid", padding, gap: grid.columnGap ?? 0 };
    if (grid.columns?.length) layout.columns = grid.columns.length;
    return layout;
  }
  const column = spec.dir.startsWith("column");
  return { type: "flex", direction: column ? "column" : "row",
    gap: (column ? spec.rowGap : spec.columnGap) ?? 0, padding };
}

function exportNode(shape, parent, images) {
  const { name, type, width, height } = shape;
  const node = {
    name, type, width, height,
    x: parent ? shape.parentX ?? shape.x - parent.x : 0,
    y: parent ? shape.parentY ?? shape.y - parent.y : 0,
    rotation: shape.rotation ?? 0,
  };
  if (![width, height, node.x, node.y, node.rotation].every(Number.isFinite)
      || width <= 0 || height <= 0) {
    throw new Error(name + ": check position and give this layer positive dimensions.");
  }

  const fills = Array.isArray(shape.fills) ? shape.fills : [];
  const fill = fills[0];
  if (type === "text") node.text = shape.characters;
  if (fill?.fillColorGradient) {
    node.gradient = gradientOf(fill.fillColorGradient, node);
  } else if (fill?.fillColor) {
    node[type === "text" ? "textColor" : "fill"] = rgb(fill.fillColor);
  }
  const image = fills.find(f => f.fillImage)?.fillImage;
  if (image) {
    node.image = image.name || name;
    if (images) {
      // Shape.export renders the visible layer, so keep different crops separate.
      const stem = node.image.replace(/\.[^.]+$/, "").replace(/[^a-z0-9_-]/gi, "_").slice(0, 70);
      node.image = (stem || "image") + "-" + shape.id + ".png";
      images.push({ shape, name: node.image });
    }
  }
  const radius = shape.borderRadius;
  if (Number.isFinite(radius) && radius > 0) node.cornerRadius = radius;
  const stroke = shape.strokes?.[0];
  if (stroke?.strokeColor && stroke.strokeWidth > 0) {
    node.stroke = { color: rgb(stroke.strokeColor), thickness: stroke.strokeWidth };
  }
  if (type === "board") {
    const layout = layoutOf(shape);
    if (layout) node.layout = layout;
  }
  if (type === "board" || type === "group") {
    node.children = shape.children.filter(child => !child.hidden)
      .map(child => exportNode(child, shape, images));
  }
  return node;
}

function selection() {
  const selected = penpot.selection;
  return selected.length === 1 && selected[0].type === "board" ? selected[0] : null;
}

function refresh() {
  const board = selection();
  penpot.ui.sendMessage({ type: "selection", name: board?.name ?? null });
}

penpot.ui.onMessage(async message => {
  if (message?.type === "ready") return refresh();
  if (message?.type !== "export" && message?.type !== "send") return;
  try {
    const board = selection();
    if (!board) throw new Error("Select exactly one board in Penpot.");
    if (message.type === "send") {
      const jobs = [];
      const tree = exportNode(board, null, jobs);
      const images = [];
      for (const { shape, name } of jobs) {
        const bytes = await shape.export({ type: "png", scale: 1 });
        // A binary string avoids millions of boxed numbers in the UI message.
        let binary = "";
        for (let i = 0; i < bytes.length; i += 16384) {
          binary += String.fromCharCode(...bytes.slice(i, i + 16384));
        }
        images.push({ name, binary });
      }
      penpot.ui.sendMessage({ type: "send", board: tree, images });
      return;
    }
    const data = JSON.stringify(exportNode(board), null, 2) + "\n";
    penpot.ui.sendMessage({ type: "download", name: board.name, data });
  } catch (error) {
    penpot.ui.sendMessage({ type: "error", message: error.message });
  }
});
penpot.ui.open("Penpot to Rojo", "", { width: 350, height: 285 });
penpot.on("selectionchange", refresh);
