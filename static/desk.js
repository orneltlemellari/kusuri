(() => {
  const card = el("section", "");
  card.id = "memory";
  card.innerHTML =
    '<nav><h3>Case memory</h3><small id="store"></small></nav><p>Attach trusted, fictional evidence. Files replace the conversation. Extracted text and questions stay in the case database.</p><button id="attach">+ PDF or Excel</button> <input hidden id="doc" type="file" accept=".xlsx,.pdf"><button id="clear">Clear case</button><p id="docs"></p><div id="history"></div>';
  document.querySelector(".agent").after(card);
  const chart = el("div", "", "chart");
  $("list").after(chart);
  const flags = el("div", "", "checks");
  document.querySelector(".summary").after(flags);
  let revision = 0;
  const request = (path, more = {}) =>
    api(path, { csv, batch: current.batch, excluded, ...more });
  function quote(c) {
    const box = el("blockquote", c.excerpt);
    box.append(el("small", c.source + " · " + c.location));
    return box;
  }
  function paint(data) {
    $("store").textContent =
      data.store + " · " + data.history.length + " turns";
    $("docs").textContent = data.documents.join(" / ");
    $("history").replaceChildren(
      ...data.history
        .slice()
        .reverse()
        .map((t) => {
          const turn = el("details", "");
          turn.append(el("summary", t.question), el("p", t.summary));
          if (t.citation) turn.append(quote(t.citation));
          return turn;
        }),
    );
    flags.replaceChildren(
      el("b", "✓  Match count independently checked"),
      ...data.flags.map((f) => el("div", f)),
    );
  }
  window.refreshDesk = async () => {
    const ticket = ++revision;
    chart.replaceChildren(
      el("h3", "Absolute gaps"),
      el("small", "Largest first · up to 6"),
    );
    const ranked = [...groups]
      .sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap))
      .slice(0, 6);
    for (const g of ranked) {
      const line = el("button", g.batch);
      line.append(el("small", money(g.gap)));
      const bar = el("progress", "");
      bar.max = Math.abs(ranked[0].gap) || 1;
      bar.value = Math.abs(g.gap);
      line.append(bar);
      line.setAttribute("aria-pressed", String(current === g));
      line.onclick = () => switchTo(g);
      chart.append(line);
    }
    flags.replaceChildren();
    for (const id of ["history", "docs", "store"]) $(id).replaceChildren();
    try {
      const data = await request("context");
      if (ticket === revision) paint(data);
    } catch (e) {
      if (ticket === revision) flags.textContent = e.message;
    }
  };
  window.afterRun = async (answer) => {
    if (answer.citation) $("trace").prepend(quote(answer.citation));
    else $("trace").append(el("small", "No supporting passage selected."));
    await window.refreshDesk();
  };
  $("attach").onclick = () => $("doc").click();
  $("doc").onchange = () =>
    work(async () => {
      const f = $("doc").files[0];
      $("doc").value = "";
      if (!f) return;
      if (f.size > 1000000) throw Error("Choose a document under 1 MB.");
      if (
        $("history").children.length &&
        !confirm(
          "Replace the conversation for all scenarios with a fresh review?",
        )
      )
        return;
      const buf = new Uint8Array(await f.arrayBuffer());
      let raw = "";
      for (let i = 0; i < buf.length; i += 8192)
        raw += String.fromCharCode(...buf.subarray(i, i + 8192));
      await request("attach", { name: f.name, content: btoa(raw) });
      render();
    });
  $("clear").onclick = () =>
    work(async () => {
      if (
        !confirm(
          "Delete all documents and conversations for this batch, including what-if scenarios?",
        )
      )
        return;
      await request("clear");
      render();
    });
})();
