const $ = (id) => document.getElementById(id);
const money = (c) =>
  new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR" }).format(
    c / 100,
  );
function el(tag, text, cls) {
  const e = document.createElement(tag);
  e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
async function api(path, data) {
  const r = await fetch(
    "/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const result = await r.json();
  if (!r.ok) throw Error(result.error || "Request failed.");
  return result;
}
let csv,
  groups,
  current,
  excluded = [],
  outcome,
  answer = null,
  online = false,
  busy = false;
const notes = new Map();
function update() {
  for (const e of document.querySelectorAll("button,input,#question"))
    e.disabled = busy;
  $("run").disabled = busy || !online || !current;
  $("export").disabled = busy || !current;
  $("run").textContent = busy ? "Working…" : "Investigate";
}
async function work(fn) {
  if (busy) return;
  busy = true;
  update();
  $("error").hidden = true;
  try {
    await fn();
  } catch (e) {
    $("error").textContent = e.message;
    $("error").hidden = false;
  } finally {
    busy = false;
    update();
  }
}
function download(name, data, type) {
  const a = el("a", "");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}
async function status() {
  const s = await api("status");
  online = s.online;
  $("status").className = online ? "live" : "";
  $("status").textContent = (online ? "● Ready · " : "○ Offline · ") + s.model;
  $("pull").textContent = "ollama pull " + s.model;
  update();
}
function switchTo(g) {
  current = g;
  outcome = g;
  excluded = [];
  $("note").value = notes.get(g.batch) || "";
  render();
}
async function load(raw, demo) {
  const data = await api("load", { csv: raw });
  csv = raw;
  groups = data;
  notes.clear();
  $("origin").textContent = demo ? "SYNTHETIC DATA" : "LOCAL CSV";
  $("count").textContent = "· " + groups.length;
  $("list").replaceChildren(
    ...groups.map((g) => {
      const button = el("button", g.batch);
      button.append(el("small", g.state + " · " + money(g.gap)));
      button.onclick = () => switchTo(g);
      return button;
    }),
  );
  switchTo(groups[0]);
}
function render() {
  window.refreshDesk?.();
  answer = null;
  $("trace").replaceChildren();
  Array.from($("list").children).forEach((e, i) =>
    e.setAttribute("aria-pressed", groups[i] === current),
  );
  $("batch").textContent =
    current.batch + (excluded.length ? " · What if" : "");
  $("badge").textContent = outcome.state;
  $("badge").className = outcome.state === "Balanced" ? "ok" : "";
  for (const key of ["gap", "sales", "paid"])
    $(key).textContent = money(outcome[key]);
  const records = outcome.rows;
  $("pathsCount").textContent =
    outcome.count > 8
      ? "First 8 of " + outcome.count
      : String(outcome.count) + " exact";
  $("paths").replaceChildren(
    ...outcome.paths.map((path) => {
      const rows = path.map((id) => records.find((x) => x.id === id));
      const box = el("div", "", "path");
      box.append(
        el("b", rows.map((x) => x.kind + " " + money(x.cents)).join(" + ")),
        el("small", path.join("  /  ")),
      );
      return box;
    }),
  );
  $("why").textContent = {
    Ambiguous:
      "Several paths fit. A numerical match cannot establish the cause.",
    Candidate: "One path fits. Verify it against the statement.",
    Unresolved: "No included combination matches the shortfall.",
    Overpaid:
      "Bank deposits exceed sales. Deductions cannot explain an excess.",
    Balanced: "Batch totals match. Individual entries still need review.",
  }[outcome.state];
  if (outcome.split) {
    const s = outcome.split;
    $("why").append(
      el("strong", "Was " + s.id + " deducted?"),
      el(
        "span",
        "If yes, " +
          s.yes +
          " of " +
          outcome.count +
          " remain. If no, " +
          s.no +
          " remain.",
      ),
    );
  }
  $("rows").replaceChildren(
    ...records.map((row) => {
      const line = el("label", "", "entry");
      if (!["sale", "deposit"].includes(row.kind)) {
        const box = el("input", "");
        box.type = "checkbox";
        box.checked = !excluded.includes(row.id);
        box.onchange = () =>
          work(async () => {
            const next = box.checked
              ? excluded.filter((id) => id !== row.id)
              : [...excluded, row.id];
            try {
              outcome = await api("preview", {
                csv,
                batch: current.batch,
                excluded: next,
              });
              excluded = next;
              render();
            } catch (e) {
              box.checked = !box.checked;
              throw e;
            }
          });
        line.append(box);
      }
      line.append(
        el("small", row.id),
        el("span", row.kind),
        el("b", money(row.cents)),
      );
      return line;
    }),
  );
}
$("note").oninput = () => notes.set(current.batch, $("note").value);
$("reset").onclick = () => switchTo(current);
$("sample").onclick = () =>
  work(async () => load((await api("example")).csv, true));
$("template").onclick = (e) => {
  e.preventDefault();
  work(async () =>
    download("settlements.csv", (await api("example")).csv, "text/csv"),
  );
};
$("import").onclick = () => $("file").click();
$("file").onchange = () =>
  work(async () => {
    const f = $("file").files[0];
    $("file").value = "";
    if (!f) return;
    if (f.size > 200000) throw Error("Choose a file under 200 KB.");
    await load(await f.text(), false);
  });
$("refresh").onclick = () => work(status);
$("export").onclick = () =>
  download(
    "kusuri-" + current.batch + ".json",
    JSON.stringify(
      {
        version: 1,
        currency: "EUR",
        batch: current.batch,
        excluded,
        analysis: outcome,
        investigation: answer,
        note: $("note").value,
      },
      null,
      2,
    ),
    "application/json",
  );
document.querySelector("form").onsubmit = (e) => {
  e.preventDefault();
  work(async () => {
    answer = null;
    $("trace").replaceChildren(el("p", "Checking local evidence…"));
    try {
      answer = await api("investigate", {
        csv,
        batch: current.batch,
        excluded,
        question: $("question").value,
      });
      $("trace").replaceChildren(
        ...answer.trace.map((x, i) => {
          const item = el("article", "");
          item.append(
            el("b", i + 1 + " · " + x.tool),
            el("small", x.source + " · " + x.detail),
            el("small", x.refs.join("  /  ")),
          );
          return item;
        }),
        el("p", answer.summary),
        el("p", answer.next),
      );
      await window.afterRun?.(answer);
    } catch (err) {
      $("trace").replaceChildren(el("p", err.message));
      await status();
    }
  });
};
work(async () => {
  await load((await api("example")).csv, true);
  await status();
});
