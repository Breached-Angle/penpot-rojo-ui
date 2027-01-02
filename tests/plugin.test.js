// Run with Node 18+. Exercise both sides of the plugin without a Penpot login.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const read = file => fs.readFileSync(path.join(__dirname, "../plugin", file), "utf8");
const manifest = JSON.parse(read("manifest.json"));
let posted, receive, changed, listener, blob, filename;
const send = {}, button = {}, title = {}, note = {};
const parent = { postMessage: data => receive(data) };
const penpot = {
  selection: [],
  on(event, fn) { assert.equal(event, "selectionchange"); changed = fn; },
  ui: {
    open() {},
    onMessage(fn) { receive = fn; },
    sendMessage(data) { listener({ source: parent, data }); },
  },
};
vm.runInNewContext(read(manifest.code), { penpot });
vm.runInNewContext(read("index.html").split("<script>")[1].split("</script>")[0], {
  parent, Blob, btoa, fetch: async (url, request) => {
    assert.equal(url, "http://127.0.0.1:4401/export");
    posted = JSON.parse(request.body);
    return { ok: true, json: async () => ({ model: "test.rbxmx", skipped: [] }) };
  }, setTimeout() {},
  URL: { createObjectURL(value) { blob = value; return "blob:mock"; } },
  window: { addEventListener(event, fn) { listener = fn; } },
  document: {
    querySelector: tag => ({ h3: title, "#download": button, "#send": send, p: note })[tag],
    body: { append() {} },
    createElement: () => ({ click() { filename = this.download; }, remove() {} }),
  },
});
assert.equal(button.disabled, true);
const rect = { name: "Card_btn_ratio", type: "rect", width: 60, height: 80,
  parentX: 10, parentY: 20, rotation: -7, borderRadius: 6,
  strokes: [{ strokeColor: "#abcdef", strokeWidth: 2 }],
  fills: [{ fillColorGradient: { startX: 0, startY: 0, endX: 0, endY: 1,
    stops: [{ offset: 1, color: "#fff" }, { offset: 0.1, color: "#000" }] } }],
};
const board = { type: "board", name: "Race/Test", x: 700, y: -25, width: 300, height: 200,
  children: [rect, { ...rect, hidden: true },
    { type: "group", name: "Group", width: 100, height: 90, x: 800, y: 0,
      children: [{ type: "text", name: "Title", characters: "A & B", width: 50,
        height: 30, x: 810, y: 4, fills: [{ fillColor: "#fff" }] }] },
    { ...rect, name: "Icon_btn", id: "123", export: async () => Uint8Array.of(1, 2, 3), fills: [{ fillImage: { name: "flag.png" } }] },
  ],
};
for (const invalid of [[rect], [board, rect]]) {
  penpot.selection = invalid;
  changed();
  assert.equal(button.disabled, true);
}
penpot.selection = [board];
changed();
assert.equal(button.disabled, false);
assert.equal(title.textContent, board.name);
button.onclick();
assert.equal(filename, "Race_Test.json");
async function check() {
  const data = JSON.parse(await blob.text());
  assert.equal(data.x, 0);
  assert.equal(data.children.length, 3);
  const [card, group, icon] = data.children;
  assert.equal(card.gradient.rotation, 90);
  assert.deepEqual(card.gradient.stops.map(s => s.offset), [0, 0.1, 1]);
  assert.equal(card.cornerRadius, 6);
  assert.equal(card.stroke.thickness, 2);
  assert.equal(card.rotation, -7);
  assert.equal(group.children[0].x, 10);
  assert.equal(group.children[0].text, "A & B");
  assert.equal(icon.image, "flag.png");
  send.onclick();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(posted.images[0].data, "AQID");
  assert.equal(posted.board.children[2].image, "flag-123.png");
  board.flex = { dir: "column", rowGap: 4, topPadding: 8 };
  button.onclick();
  const flex = JSON.parse(await blob.text()).layout;
  assert.equal(flex.gap, 4);
  assert.equal(flex.padding.top, 8);
  delete board.flex;
  board.grid = { columns: [{}, {}], columnGap: 7 };
  button.onclick();
  assert.equal(JSON.parse(await blob.text()).layout.columns, 2);
  rect.width = 0;
  button.onclick();
  assert.match(note.textContent, /positive dimensions/);
  process.stdout.write(JSON.stringify(data));
}
check().catch(error => { console.error(error); process.exitCode = 1; });
