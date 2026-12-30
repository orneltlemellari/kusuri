"""Bundle a network-free demo of the sample scenarios and recorded agent calls."""
import itertools
import json
from pathlib import Path

from app import EXAMPLE
from ledger import TOOLS, parse, reconcile


def as_js(value):
    return json.dumps(value).replace("<", "\\u003c")


def build():
    groups = parse(EXAMPLE)
    states = {}
    for batch, rows in groups.items():
        ids = sorted(row["id"] for row in rows if row["kind"] in TOOLS)
        for n in range(len(ids) + 1):
            for selected in itertools.combinations(ids, n):
                key = batch + ":" + ",".join(selected)
                states[key] = reconcile(rows, selected)
    recordings = json.loads(Path("docs/benchmark.json").read_text(encoding="utf8"))
    data = {
        "csv": EXAMPLE,
        "batches": list(groups),
        "scenarios": states,
        "runs": [item["observed"] for item in recordings],
    }
    html = Path("static/index.html").read_text(encoding="utf8")
    html = html.replace('<script src="/desk.js"></script>', "").replace('<link href="/desk.css" rel="stylesheet" />', "")
    css = Path("static/style.css").read_text(encoding="utf8")
    js = Path("static/app.js").read_text(encoding="utf8")
    shim = """
    async function api(path,data){
      if (path==='example') return {csv:demo.csv}
      if (path==='load') return demo.batches.map(batch=>({batch,...demo.scenarios[batch+':']}))
      if (path==='preview') return demo.scenarios[data.batch+':'+[...data.excluded].sort().join(',')]
      if (path==='status') return {online:true,model:'Replay'}
      if (path==='investigate') return {...demo.runs[Number(picker.value)],recorded:true}
      throw Error('Unsupported replay operation')
    }
    const picker=document.createElement('select')
    picker.setAttribute('aria-label','Recorded question')
    demo.runs.forEach((r,i)=>picker.add(new Option(r.question,String(i))))
    picker.value='4'
    $('question').before(picker)
    picker.onchange=()=>{answer=null;$('trace').replaceChildren()}
    document.querySelector('label[for=question]').textContent='Choose a recorded question'
    document.querySelector('label[for=question]').removeAttribute('for')
    document.querySelector('.agent h3').textContent='Recorded agent'
    document.querySelector('.agent details').hidden=true
    function updateReplay(){
      const valid=current && current.batch==='KS-1042' && !excluded.length
      $('status').textContent=valid?'Qwen3 0.6B · recorded locally · no live AI':'Reset KS-1042 to replay the agent'
      picker.disabled=busy||!valid
      $('run').disabled=busy||!valid
      $('run').textContent='Replay investigation'
    }
    """
    js = js[:js.index("async function api")] + shim + js[js.index("let csv,"):]
    js = js.replace('busy ? "Working…" : "Investigate";','busy ? "Working…" : "Investigate"; updateReplay();')
    js = js.replace("  render();\n}", "  render();updateReplay();\n}")
    css += '#import,#file,#refresh,#question{display:none}select{width:100%;padding:10px;margin:12px 0;font:inherit;border:1px solid #ccd5cc;border-radius:8px}'
    html = html.replace('<link href="/style.css" rel="stylesheet" />', '<style>'+css+'</style>')
    html = html.replace('<script src="/app.js"></script>', '<script>const demo='+as_js(data)+';'+js+'</script>')
    return html.replace('Settlement desk','Offline replay')


if __name__ == '__main__':
    Path('Kusuri-Demo.html').write_text(build(), encoding='utf8')
