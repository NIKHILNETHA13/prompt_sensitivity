const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

async function api(url, opts = {}) {
  const r = await fetch(url, { headers: { 'Accept': 'application/json', ...(opts.headers||{}) }, ...opts });
  const t = await r.text(); let d = null; try { d = t ? JSON.parse(t) : null; } catch { d = { raw: t }; }
  if (!r.ok) throw new Error((d && (d.detail || d.error)) || `HTTP ${r.status}`);
  return d;
}

function showPage(p) {
  document.querySelectorAll('.page').forEach(x => x.classList.toggle('active', x.id === `page-${p}`));
  document.querySelectorAll('.nav[data-page]').forEach(x => x.classList.toggle('active', x.dataset.page === p));
  const titles={dashboard:['Dashboard','LLM evaluation with prompt sensitivity quantification'],datasets:['Dataset Management','Browse, validate, and create reproducible subsets (real HF data)'],models:['Model Integration','Configure and test hosted LLM providers (real calls, free tier only)'],prompts:['Prompt Variations','Controlled, versioned prompt set for sensitivity experiments'],experiments:['Experiments','Run and inspect real prompt-sensitivity experiments'],evaluation:['Answer Evaluation','Score real model responses against ground truth (separate from raw data)'],analysis:['Sensitivity & Ranking Analysis','Quantify prompt sensitivity, rankings, reversals, and correlations']};
  const t=titles[p]||titles.dashboard; $('#title').textContent=t[0]; $('#subtitle').textContent=t[1];
}

async function loadSystem() {
  const pill = $('#api-pill');
  try {
    const [h, i] = await Promise.all([api('/api/health'), api('/api/info')]);
    pill.textContent = 'API ok'; pill.className = 'pill ok';
    $('#sys').textContent = JSON.stringify({ health: h, info: i }, null, 2);
  } catch (e) {
    pill.textContent = 'API down'; pill.className = 'pill bad';
    $('#sys').textContent = 'API unreachable. Start server:\n$env:PYTHONPATH=\'.\'; python -m uvicorn backend.app.main:app --reload\n\n' + e;
  }
}

let DS_META = [];
function fillSplits() {
  const key = $('#ds-key').value;
  const meta = DS_META.find(d => d.key === key);
  const splits = (meta && meta.available_splits) || ['test'];
  const sel = $('#ds-split');
  sel.innerHTML = splits.map(s => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
  if (meta && meta.default_split) sel.value = meta.default_split;
}

async function loadDatasets() {
  const el = $('#ds-list'); el.textContent = 'Loading registry…';
  try {
    const d = await api('/api/datasets');
    DS_META = d.datasets || [];
    $('#c-ds').textContent = DS_META.length;
    const keySel = $('#ds-key');
    keySel.innerHTML = DS_META.map(x => `<option value="${esc(x.key)}">${esc(x.name)} (${esc(x.key)})</option>`).join('');
    fillSplits();
    el.innerHTML = DS_META.map(x => `<div class="item"><b>${esc(x.name)}</b> <span class="pill">${esc(x.task_type)}</span><div class="muted">${esc(x.description)}</div><div class="muted">HF: ${esc(x.hf_path)} ${x.hf_config? '('+esc(x.hf_config)+')':''} • Splits: ${esc((x.available_splits||[]).join(', '))} • ~${esc(x.approx_download||'')}</div><div class="muted">Answer: ${esc(x.answer_format)}</div></div>`).join('') || '<div class="muted">None</div>';
  } catch (e) { el.innerHTML = `<div class="err">${esc(e)}</div>`; }
}

async function loadInfo() {
  const key = $('#ds-key').value, split = $('#ds-split').value;
  const out = $('#ds-info'); out.textContent = 'Loading (may download/cache on first run)…';
  try { out.textContent = JSON.stringify(await api(`/api/datasets/${encodeURIComponent(key)}?split=${encodeURIComponent(split)}`), null, 2); }
  catch (e) { out.textContent = 'Error: ' + e; }
}

function renderRows(rows) {
  if (!rows || !rows.length) return '<div class="muted">No rows.</div>';
  return `<div class="table-wrap"><table><thead><tr><th>#</th><th>question_id</th><th>src</th><th>question</th><th>reference/constraints</th></tr></thead><tbody>${rows.map(r=>{
    const ref = typeof r.reference_answer === 'object' ? JSON.stringify(r.reference_answer) : r.reference_answer;
    const q = String(r.question ?? '').slice(0, 280);
    return `<tr><td>${esc(r.subset_index)}</td><td>${esc(r.question_id)}</td><td>${esc(r.source_index)}</td><td>${esc(q)}</td><td><pre style="white-space:pre-wrap;margin:0;font-family:var(--mono);font-size:.75rem">${esc(String(ref).slice(0,400))}</pre></td></tr>`;
  }).join('')}</tbody></table></div>`;
}

async function loadSample() {
  const key=$('#ds-key').value, split=$('#ds-split').value, n=$('#samp-n').value, seed=$('#samp-seed').value;
  const el = $('#ds-sample'); el.textContent = 'Fetching real sample…';
  try { const d = await api(`/api/datasets/${encodeURIComponent(key)}/sample?split=${encodeURIComponent(split)}&n=${n}&seed=${seed}`); el.innerHTML = `<div class="muted">Showing ${d.count} of ${d.total_in_split} (seed ${d.seed})</div>` + renderRows(d.rows); }
  catch (e) { el.innerHTML = `<div class="err">${esc(e)}</div>`; }
}

async function createManifest() {
  const key=$('#ds-key').value, split=$('#ds-split').value, n=parseInt($('#man-n').value||20,10), seed=parseInt($('#man-seed').value||42,10);
  const out=$('#man-out'); out.textContent='Creating manifest (loads/validates data)…';
  try { const d = await api(`/api/datasets/${encodeURIComponent(key)}/manifest`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({split,n_questions:n,seed})}); out.textContent = JSON.stringify(d, null, 2); loadManifests(); }
  catch(e){ out.textContent='Error: '+e; }
}

async function loadManifests() {
  const el=$('#man-list');
  try { const d = await api('/api/datasets/manifests'); const ms=d.manifests||[]; if(!ms.length){el.innerHTML='<div class="muted">No manifests yet.</div>';return;} el.innerHTML = ms.slice(0,20).map(m=>`<div class="item"><b>${esc(m.manifest_id)}</b><div class="muted">${esc(m.dataset_key)} • ${esc(m.split)} • n=${esc(m.items_count ?? m.selection?.n_questions)} • seed=${esc(m.selection?.seed ?? '')}</div><div class="muted">valid: ${esc(String(m.validation?.schema_valid))} • ${esc(m.path||'')}</div></div>`).join(''); }
  catch(e){ el.innerHTML=`<div class="err">${esc(e)}</div>`; }
}


let MODELS = [];
async function loadModels() {
  const el = $('#models-list'); if (!el) return;
  el.textContent = 'Loading models…';
  try {
    const d = await api('/api/models');
    MODELS = d.models || [];
    $('#models-cfg-path').textContent = d.config_path || '—';
    const enabled = MODELS.filter(m => m.enabled).length;
    if ($('#c-models')) $('#c-models').textContent = MODELS.length;
    renderExpModels();
    const sel = $('#model-test-id');
    if (sel) sel.innerHTML = MODELS.map(m => `<option value="${esc(m.id)}">${esc(m.display_name || m.id)} ${m.enabled ? '' : '(disabled)'}${m.api_key_configured ? '' : ' [no key]'}</option>`).join('') || '<option value="">No models</option>';
    el.innerHTML = MODELS.map(m => {
      const key = m.api_key_configured ? '<span class="pill ok">key set</span>' : `<span class="pill bad">key missing</span>`;
      const en = m.enabled ? '<span class="pill ok">enabled</span>' : '<span class="pill muted">disabled</span>';
      return `<div class="item"><div class="row between"><b>${esc(m.display_name || m.id)}</b><div class="row" style="gap:6px">${en}${key}</div></div>
        <div class="muted">id: ${esc(m.id)} • provider: ${esc(m.provider)} • model: ${esc(m.model)} • hosting: ${esc(m.hosting||'hosted')}</div>
        <div class="muted">base: ${esc(m.api_base||'—')} • key env: ${esc(m.api_key_env||'—')} • free_tier_only: ${esc(String(m.free_tier_only))}</div>
        <div class="muted">params: ${esc(JSON.stringify(m.default_params||{}))}</div>
        ${m.notes ? `<div class="muted">notes: ${esc(m.notes)}</div>` : ''}</div>`;
    }).join('') || '<div class="muted">No models registered.</div>';
  } catch (e) { el.innerHTML = `<div class="err">${esc(e)}</div>`; }
}

async function testModel() {
  const id = ($('#model-test-id')||{}).value; const out = $('#model-test-out');
  if (!out) return;
  if (!id) { out.textContent = 'No model selected.'; return; }
  const prompt = ($('#model-test-prompt')||{}).value || 'Reply with the word: pong';
  out.textContent = 'Running real API test (this uses provider quota)…';
  try {
    const d = await api(`/api/models/${encodeURIComponent(id)}/test`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({prompt})});
    out.textContent = JSON.stringify(d, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e; }
}



let PROMPTS = [];
let MANIFESTS = [];

async function loadPrompts() {
  const el = $('#prompts-list'); if (!el) return;
  el.textContent = 'Loading prompts…';
  try {
    const d = await api('/api/prompts');
    PROMPTS = d.prompts || [];
    el.innerHTML = PROMPTS.map(p => `<div class="item"><div class="row between"><b>${esc(p.id)} — ${esc(p.name)}</b><span class="pill">${esc(p.version)}</span></div>
      <div class="muted">${esc(p.description)}</div>
      <div class="muted">Control: ${esc(p.control_note||'')}</div>
      <pre class="code small" style="margin-top:6px">${esc(p.template||'')}</pre></div>`).join('') || '<div class="muted">None</div>';
    renderExpPrompts();
  } catch(e){ el.innerHTML = `<div class="err">${esc(e)}</div>`; }
}

function renderExpPrompts() {
  const el = $('#exp-prompts'); if (!el) return;
  if (!PROMPTS.length) { el.innerHTML = '<div class="muted">No prompts loaded.</div>'; return; }
  el.innerHTML = PROMPTS.map(p => `<label style="display:flex;gap:6px;align-items:flex-start;margin:4px 0"><input type="checkbox" class="exp-prompt" value="${esc(p.id)}" checked> <span><b>${esc(p.id)}</b> <span class="muted">${esc(p.name)}</span></span></label>`).join('');
}

function renderExpModels() {
  const el = $('#exp-models'); if (!el) return;
  const ms = (MODELS||[]).filter(m => m.enabled && m.api_key_configured);
  if (!ms.length) { el.innerHTML = '<div class="muted">No enabled/configured models. Check Models page.</div>'; return; }
  el.innerHTML = ms.map(m => `<label style="display:flex;gap:6px;align-items:flex-start;margin:4px 0"><input type="checkbox" class="exp-model" value="${esc(m.id)}"> <span><b>${esc(m.display_name||m.id)}</b> <span class="muted">${esc(m.provider)} • ${esc(m.hosting||'')}</span></span></label>`).join('');
}

async function loadExpOptions() {
  // manifests + ensure models/prompts loaded
  const msel = $('#exp-manifest');
  try {
    if (!MODELS.length) await loadModels(); else renderExpModels();
    renderExpModels();
    if (!PROMPTS.length) await loadPrompts(); else renderExpPrompts();
    const d = await api('/api/datasets/manifests');
    MANIFESTS = d.manifests || [];
    if (msel) msel.innerHTML = MANIFESTS.map(m => `<option value="${esc(m.manifest_id)}">${esc(m.manifest_id)} (${esc(m.dataset_key)} n=${esc(m.items_count ?? m.selection?.n_questions ?? '?')})</option>`).join('') || '<option value="">No manifests</option>';
  } catch(e){ if(msel) msel.innerHTML = `<option value="">Error loading manifests</option>`; const out=$('#exp-run-out'); if(out) out.textContent='Error loading options: '+e; }
}

async function runExperiment() {
  const out = $('#exp-run-out'); if (!out) return;
  const manifest_id = ($('#exp-manifest')||{}).value;
  const model_ids = Array.from(document.querySelectorAll('.exp-model:checked')).map(x=>x.value);
  const prompt_ids = Array.from(document.querySelectorAll('.exp-prompt:checked')).map(x=>x.value);
  if (!manifest_id) { out.textContent='Select a manifest.'; return; }
  if (!model_ids.length) { out.textContent='Select at least one enabled/configured model.'; return; }
  if (!prompt_ids.length) { out.textContent='Select at least one prompt.'; return; }
  const params = { temperature: parseFloat($('#exp-temp').value||'0'), top_p: parseFloat($('#exp-topp').value||'1'), max_tokens: parseInt($('#exp-maxt').value||'256',10) };
  const resume = !!($('#exp-resume')||{}).checked;
  out.textContent = `Starting experiment (background)…\nmanifest=${manifest_id}\nmodels=${model_ids.join(', ')}\nprompts=${prompt_ids.join(', ')}\nparams=${JSON.stringify(params)}\n\nServer returns immediately; progress saved incrementally. Refresh Runs / Load details to monitor.`;
  try {
    const d = await api('/api/experiments/run', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({manifest_id, model_ids, prompt_ids, params, resume})});
    out.textContent = JSON.stringify(d, null, 2);
    loadRuns();
  } catch(e){ out.textContent = 'Error: ' + e; }
}

async function loadRuns() {
  const el = $('#runs-list'); if (!el) return;
  try {
    const d = await api('/api/experiments');
    const runs = d.runs || [];
    if (!runs.length) { el.innerHTML = '<div class="muted">No runs yet.</div>'; return; }
    el.innerHTML = runs.slice(0,15).map(r => {
      const s = r.summary || {}; const m = r.meta || {};
      return `<div class="item"><b>${esc(r.run_id)}</b> <span class="pill ${m.status==='completed'?'ok':(m.status==='aborted'?'bad':'muted')}">${esc(m.status||'?')}</span>
        <div class="muted">${esc(m.dataset_key||'')} • models: ${esc((m.model_ids||[]).join(', '))} • prompts: ${esc((m.prompt_ids||[]).length)} • cells ${esc(s.completed_cells ?? '?')}/${esc(s.planned_cells ?? m.planned_cells ?? '?')} ok=${esc(s.ok ?? '?')} err=${esc(s.errors ?? '?')}</div>
        <div class="muted">${esc(r.path||'')}</div></div>`;
    }).join('');
  } catch(e){ el.innerHTML = `<div class="err">${esc(e)}</div>`; }
}

async function loadRunDetail() {
  const id = ($('#run-id')||{}).value?.trim(); const out = $('#run-detail'); if (!out) return;
  if (!id) { out.textContent='Enter a run_id.'; return; }
  out.textContent = 'Loading…';
  try { const d = await api(`/api/experiments/${encodeURIComponent(id)}`); out.textContent = JSON.stringify(d, null, 2); }
  catch(e){ out.textContent = 'Error: ' + e; }
}




async function loadEvalOptions() {
  const sel = $('#eval-run'); if (!sel) return;
  try {
    const d = await api('/api/experiments');
    const runs = (d.runs || []).filter(r => ((r.meta||{}).status==='completed') || ((r.summary||{}).completed_cells>0));
    sel.innerHTML = runs.map(r => `<option value="${esc(r.run_id)}">${esc(r.run_id)} (${esc((r.meta||{}).dataset_key||'')} ${esc((r.meta||{}).status||'')})</option>`).join('') || '<option value="">No runs</option>';
  } catch(e){ sel.innerHTML = `<option value="">Error</option>`; }
}
async function runEvaluation() {
  const id = ($('#eval-run')||{}).value; const out = $('#eval-run-out'); const force = !!($('#eval-force')||{}).checked;
  if(!out) return; if(!id){ out.textContent='Select a run.'; return; }
  out.textContent = 'Evaluating (reading saved results, writing separate evaluation artifacts)…';
  try {
    const d = await api(`/api/evaluation/${encodeURIComponent(id)}?force=${force}`, {method:'POST'});
    out.textContent = JSON.stringify(d, null, 2);
    if($('#eval-id')) $('#eval-id').value = id;
    loadEvaluations(); loadAnalOptions();
    await loadEvaluationRows(id);
  }
  catch(e){ out.textContent='Error: '+e; }
}
async function loadEvaluations() {
  const el = $('#evals-list'); if (!el) return;
  try {
    const d = await api('/api/evaluation'); const items = d.evaluations||[];
    if(!items.length){ el.innerHTML='<div class="muted">No evaluations yet.</div>'; return; }
    el.innerHTML = items.slice(0,20).map(x=>{ const s=x.evaluation_summary||{}; const c=s.counts||{}; const rid=esc(x.run_id); return `<div class="item"><div class="row between"><b>${rid}</b><button class="btn sm" onclick="(function(){ if($('#eval-id')) $('#eval-id').value='${rid}'; loadEvaluationDetail(); })()">View</button></div><div class="muted">rows ${esc(s.rows ?? '')} • C ${esc(c.CORRECT??'')} I ${esc(c.INCORRECT??'')} U ${esc(c.UNSCORABLE??'')}</div></div>`; }).join('');
  } catch(e){ el.innerHTML=`<div class="err">${esc(e)}</div>`; }
}
async function loadEvaluationDetail() {
  const id = ($('#eval-id')||{}).value?.trim(); const out=$('#eval-detail'); if(!out) return;
  if(!id){ out.textContent='Enter a run_id.'; return; }
  out.textContent='Loading…';
  try {
    const d=await api(`/api/evaluation/${encodeURIComponent(id)}`);
    out.textContent=JSON.stringify(d,null,2);
    // also load per-question browser
    await loadEvaluationRows(id);
  } catch(e){ out.textContent='Error: '+e; }
}

function escPre(v){ return esc(typeof v==='string'?v:JSON.stringify(v,null,2)); }

async function loadEvaluationRows(runId){
  const id = runId || ($('#eval-id')||{}).value?.trim();
  if(!id) return;
  const sumEl = $('#eval-browser-summary'); const qEl = $('#eval-question-summary'); const rowsEl = $('#eval-rows');
  const outcome = ($('#eval-f-outcome')||{}).value || '';
  const model = ($('#eval-f-model')||{}).value || '';
  const prompt = ($('#eval-f-prompt')||{}).value || '';
  const q = ($('#eval-f-q')||{}).value || '';
  if(sumEl) sumEl.textContent='Loading per-question results…';
  try{
    const params = new URLSearchParams();
    if(outcome) params.set('outcome', outcome);
    if(model) params.set('model_id', model);
    if(prompt) params.set('prompt_id', prompt);
    if(q) params.set('q', q);
    params.set('limit','500');
    const d = await api(`/api/evaluation/${encodeURIComponent(id)}/rows?${params.toString()}`);

    // populate filter dropdowns (preserve selection)
    const mSel=$('#eval-f-model'), pSel=$('#eval-f-prompt');
    if(mSel){
      const cur=model; mSel.innerHTML = '<option value="">All models</option>' + (d.models||[]).map(m=>`<option value="${esc(m)}"${m===cur?' selected':''}>${esc(m)}</option>`).join('');
    }
    if(pSel){
      const cur=prompt; pSel.innerHTML = '<option value="">All prompts</option>' + (d.prompts||[]).map(p=>`<option value="${esc(p)}"${p===cur?' selected':''}>${esc(p)}</option>`).join('');
    }

    const c=d.counts||{};
    // by model/prompt table
    let bmpHtml = '<div class="anal-section" style="margin-top:0"><h4>Counts by Model × Prompt</h4><div class="table-wrap"><table class="mini-table"><thead><tr><th>Model</th><th>Prompt</th><th>CORRECT</th><th>INCORRECT</th><th>UNSCORABLE</th><th>Total</th><th>Accuracy (scored)</th></tr></thead><tbody>';
    (d.models||[]).forEach(m=>{
      (d.prompts||[]).forEach(p=>{
        const b=((d.by_model_prompt||{})[m]||{})[p]||{CORRECT:0,INCORRECT:0,UNSCORABLE:0,total:0};
        const scored=(b.CORRECT||0)+(b.INCORRECT||0);
        const acc=scored?((b.CORRECT||0)/scored):null;
        bmpHtml += `<tr><td>${esc(m)}</td><td>${esc(p)}</td><td><span class="tag ok">${b.CORRECT||0}</span></td><td><span class="tag bad">${b.INCORRECT||0}</span></td><td><span class="tag warn">${b.UNSCORABLE||0}</span></td><td>${b.total||0}</td><td><b>${acc==null?'—':(acc*100).toFixed(1)+'%'}</b></td></tr>`;
      });
    });
    bmpHtml += '</tbody></table></div></div>';

    if(sumEl) sumEl.innerHTML = `<div class="anal-grid" style="margin-bottom:10px">
      <div class="metric"><div class="m-lbl">Total cells</div><div class="m-val">${d.total_rows||0}</div></div>
      <div class="metric"><div class="m-lbl">CORRECT</div><div class="m-val"><span class="tag ok">${c.CORRECT||0}</span></div></div>
      <div class="metric"><div class="m-lbl">INCORRECT</div><div class="m-val"><span class="tag bad">${c.INCORRECT||0}</span></div></div>
      <div class="metric"><div class="m-lbl">UNSCORABLE</div><div class="m-val"><span class="tag warn">${c.UNSCORABLE||0}</span></div></div>
      <div class="metric"><div class="m-lbl">Showing (filtered)</div><div class="m-val">${d.filtered_rows||0}</div><div class="m-sub">offset ${d.offset||0}, limit ${d.limit||0}</div></div>
    </div>` + bmpHtml;

    // per-question summary (focus on questions with issues)
    const qs = d.question_summary||[];
    const qIssue = qs.filter(x=> (x.INCORRECT||0)>0 || (x.UNSCORABLE||0)>0);
    const qList = (outcome||model||prompt||q) ? qs : qIssue.slice(0,30);
    if(qEl){
      if(!qList.length){
        qEl.innerHTML = '<div class="anal-section"><h4>Questions with incorrect/unscorable results</h4><div class="muted">None in this view (all correct) or no data.</div></div>';
      } else {
        qEl.innerHTML = `<div class="anal-section"><h4>Questions ${(outcome||model||prompt||q)?'(in current view)':'with incorrect/unscorable results'} <span class="muted" style="font-weight:normal">(click question id in table to filter)</span></h4>
          <div class="table-wrap"><table class="mini-table"><thead><tr><th>Q#</th><th>Question ID</th><th>Question</th><th>C</th><th>I</th><th>U</th></tr></thead><tbody>
          ${qList.map(x=>`<tr><td>${esc(x.subset_index ?? '')}</td><td>${esc(x.question_id)}</td><td style="max-width:520px">${esc((x.question||'').slice(0,180))}${(x.question||'').length>180?'…':''}</td><td><span class="tag ok">${x.CORRECT||0}</span></td><td><span class="tag bad">${x.INCORRECT||0}</span></td><td><span class="tag warn">${x.UNSCORABLE||0}</span></td></tr>`).join('')}
          </tbody></table></div>${(!outcome&&!model&&!prompt&&!q && qIssue.length>30)?`<div class="muted" style="margin-top:6px">Showing 30 of ${qIssue.length} questions with issues.</div>`:''}</div>`;
      }
    }

    // rows table
    const rows = d.rows||[];
    if(rowsEl){
      if(!rows.length){ rowsEl.innerHTML = '<div class="muted">No rows match filters.</div>'; }
      else {
        rowsEl.innerHTML = `<div class="anal-section"><h4>Per-cell Results <span class="muted" style="font-weight:normal">(${rows.length} shown of ${d.filtered_rows})</span></h4>
          <div class="table-wrap"><table class="mini-table"><thead><tr><th>Q#</th><th>Question</th><th>Model</th><th>Prompt</th><th>Outcome</th><th>Expected</th><th>Extracted</th><th>Model answer / details</th></tr></thead><tbody>
          ${rows.map(r=>{
            const ev=r.evaluation||{}; const oc=ev.outcome||'';
            const tag = oc==='CORRECT'?'<span class="tag ok">CORRECT</span>':oc==='INCORRECT'?'<span class="tag bad">INCORRECT</span>':'<span class="tag warn">UNSCORABLE</span>';
            const ref = r.reference_answer; const gold = (ref && typeof ref==='object' && ref.gold!=null) ? ref.gold : ref;
            const ans = (r.original_text||'').trim();
            const shortAns = ans.length>400 ? ans.slice(0,400)+'…' : ans;
            const reason = ev.reason ? `<div class="muted" style="font-size:.75rem">reason: ${esc(ev.reason)}</div>` : '';
            const fin = r.finish_reason ? `<div class="muted" style="font-size:.75rem">finish: ${esc(r.finish_reason)}</div>` : '';
            return `<tr>
              <td>${esc(r.subset_index ?? '')}<div class="muted" style="font-size:.75rem">${esc(r.question_id||'')}</div></td>
              <td style="max-width:320px"><div>${esc((r.question||'').slice(0,220))}${(r.question||'').length>220?'…':''}</div></td>
              <td>${esc(r.model_id||'')}</td>
              <td>${esc(r.prompt_id||'')}</td>
              <td>${tag}${reason}${fin}</td>
              <td><pre style="white-space:pre-wrap;margin:0;font-family:var(--mono);font-size:.75rem">${escPre(gold)}</pre></td>
              <td><pre style="white-space:pre-wrap;margin:0;font-family:var(--mono);font-size:.75rem">${escPre(ev.extracted_answer)}</pre></td>
              <td style="max-width:420px"><pre style="white-space:pre-wrap;margin:0;font-family:var(--mono);font-size:.75rem">${esc(shortAns || '(empty)')}</pre></td>
            </tr>`;
          }).join('')}
          </tbody></table></div></div>`;
      }
    }
  } catch(e){
    if(sumEl) sumEl.innerHTML = `<div class="err">${esc(String(e))}</div>`;
  }
}
async function loadAnalOptions() {
  const sel = $('#anal-run'); if (!sel) return;
  try {
    const d = await api('/api/evaluation'); const items = d.evaluations||[];
    sel.innerHTML = items.map(x=>`<option value="${esc(x.run_id)}">${esc(x.run_id)}</option>`).join('') || '<option value="">No evaluations</option>';
  } catch(e){ sel.innerHTML = `<option value="">Error</option>`; }
}
async function runAnalysis() {
  const id = ($('#anal-run')||{}).value; const base = ($('#anal-baseline')||{}).value || 'P0_BASE'; const force = !!($('#anal-force')||{}).checked; const out=$('#anal-run-out');
  if(!out) return; if(!id){ out.textContent='Select an evaluated run.'; return; }
  out.textContent='Analyzing (reads evaluation, writes separate analysis artifacts)…';
  try {
    const d=await api(`/api/analysis/${encodeURIComponent(id)}?baseline_prompt=${encodeURIComponent(base)}&force=${force}`, {method:'POST'});
    out.textContent=JSON.stringify(d,null,2);
    loadAnalyses();
    // render if full summary returned
    if(d && d.analysis_summary){ if($('#anal-id')) $('#anal-id').value=id; renderAnalysisView({path:d.path, analysis_summary:d.analysis_summary, analysis_meta:d.analysis_meta}); }
    else if($('#anal-id')){ $('#anal-id').value=id; loadAnalysisDetail(); }
  }
  catch(e){ out.textContent='Error: '+e; }
}
async function loadAnalyses() {
  const el = $('#anals-list'); if (!el) return;
  try {
    const d = await api('/api/analysis'); const items = d.analyses||[];
    if(!items.length){ el.innerHTML='<div class="muted">No analyses yet.</div>'; return; }
    el.innerHTML = items.slice(0,20).map(x=>{ const s=x.analysis_summary||{}; const t=s.totals||{}; const oc=t.outcome_counts||{}; const rid=esc(x.run_id); return `<div class="item"><div class="row between"><b>${rid}</b><button class="btn sm" onclick="loadAnalysisById('${rid}')">View</button></div><div class="muted">${esc(s.dataset_key||'')} • models ${esc((s.models||[]).length)} • prompts ${esc((s.prompts||[]).length)} • reversals ${esc(t.pairwise_ranking_reversals_vs_baseline??'')}</div><div class="muted">C ${esc(oc.CORRECT??'')} I ${esc(oc.INCORRECT??'')} U ${esc(oc.UNSCORABLE??'')}</div></div>`; }).join('');
  } catch(e){ el.innerHTML=`<div class="err">${esc(e)}</div>`; }
}

async function loadAnalysisById(id){
  if($('#anal-id')) $('#anal-id').value = id;
  return loadAnalysisDetail();
}
function fmtPct(v, digits=1){ if(v===null||v===undefined||isNaN(v)) return '—'; return (v*100).toFixed(digits)+'%'; }
function fmtNum(v, digits=3){ if(v===null||v===undefined||isNaN(v)) return '—'; const n=Number(v); return Math.abs(n)>=1000?n.toFixed(1):n.toFixed(digits); }
function barHtml(v, cls=''){
  if(v===null||v===undefined||isNaN(v)) return '<div class="bar-wrap"><div class="bar" style="width:0%"></div></div>';
  const w=Math.max(0,Math.min(100,v*100)); return `<div class="bar-wrap" title="${fmtPct(v)}"><div class="bar ${cls}" style="width:${w}%"></div></div>`;
}

function explainAnalysis(s){
  const ms=s.models||[], ps=s.prompts||[], pm=s.per_model_prompt_metrics||{}, sens=s.per_model_sensitivity||{}, rev=s.ranking_reversals_vs_baseline||[], tot=s.totals||{}, oc=(tot.outcome_counts||{});
  const total=tot.evaluation_rows||0, c=oc.CORRECT||0, i=oc.INCORRECT||0, u=oc.UNSCORABLE||0;
  const scored=c+i; const acc=scored?c/scored:null;
  // best mean model
  let best=null, worst=null;
  ms.forEach(m=>{ const mean=(sens[m]?.summary_across_prompts||{}).mean; if(mean==null) return; if(!best||mean>best.mean) best={m,mean}; if(!worst||mean<worst.mean) worst={m,mean}; });
  let mostSensitive=null, leastSensitive=null;
  ms.forEach(m=>{ const r=sens[m]?.prompt_sensitivity_range; if(r==null) return; if(!mostSensitive||r>mostSensitive.r) mostSensitive={m,r}; if(!leastSensitive||r<leastSensitive.r) leastSensitive={m,r}; });
  const revCount=tot.pairwise_ranking_reversals_vs_baseline||0;
  const base=s.baseline_prompt||'P0_BASE';
  const baseOrder=((s.rankings_by_prompt||{})[base]||{}).order||[];
  let revText='No ranking reversals vs baseline.';
  if(revCount>0){ revText=`Ranking reversed in ${revCount} pairwise comparison(s) vs ${esc(base)}: winner changed from ${esc(baseOrder[0]||'?')} (P0) to ${esc((((s.rankings_by_prompt||{})[ps.find(p=>p!==base)]||{}).order||[])[0]||'other')} on other prompts.`; }
  const sensText = (mostSensitive&&leastSensitive&&ms.length>1) ? `Most prompt-sensitive: <b>${esc(mostSensitive.m)}</b> (accuracy range ${fmtPct(mostSensitive.r)}). Least sensitive: <b>${esc(leastSensitive.m)}</b> (range ${fmtPct(leastSensitive.r)}).` : `Prompt sensitivity (accuracy range/std across prompts) shown per model.`;
  const bestText = (best&&worst&&ms.length>1) ? `Highest mean accuracy across prompts: <b>${esc(best.m)}</b> (${fmtPct(best.mean)}). Lower mean: <b>${esc(worst.m)}</b> (${fmtPct(worst.mean)}).` : (best?`Mean accuracy across prompts: <b>${esc(best.m)}</b> (${fmtPct(best.mean)}).`:'');
  const unscNote = u>0 ? `<li><b>Unscorable:</b> ${u}/${total} responses could not be reliably scored (empty/truncated/ambiguous/unextractable) and are excluded from accuracy denominators but reported separately.</li>` : '';
  return `<div class="anal-section explain"><h4>Interpretation</h4><ul>
    <li><b>Overall (ground-truth scored):</b> ${c} correct, ${i} incorrect, ${u} unscorable out of ${total} cells (${fmtPct(acc)} accuracy over ${scored} scored). Dataset: <b>${esc(s.dataset_key||'?')}</b>, baseline: <b>${esc(base)}</b>.</li>
    <li>${bestText}</li>
    <li>${sensText}</li>
    <li><b>Rankings:</b> ${revText} (see per-prompt rankings below).</li>
    ${unscNote}
    <li><b>Uncertainty:</b> ${esc((s.uncertainty||{}).note||'Small samples yield wide confidence intervals; interpret cautiously.')}</li>
  </ul></div>`;
}

function renderAnalysisView(data){
  const el=$('#anal-visual'); if(!el) return;
  const s=data.analysis_summary||{}; const ms=s.models||[], ps=s.prompts||[];
  const pm=s.per_model_prompt_metrics||{}, sens=s.per_model_sensitivity||{}, ranks=s.rankings_by_prompt||{}, rev=s.ranking_reversals_vs_baseline||[], tot=s.totals||{}, oc=tot.outcome_counts||{};
  const total=tot.evaluation_rows||0, c=oc.CORRECT||0, i=oc.INCORRECT||0, u=oc.UNSCORABLE||0; const scored=c+i;
  const overall=scored?c/scored:null;

  let html = `<div class="anal-wrap">`;
  html += `<div class="anal-grid">
    <div class="metric"><div class="m-lbl">Run / Dataset</div><div class="m-val" style="font-size:1rem">${esc(s.dataset_key||'?')}</div><div class="m-sub">${esc(s.run_id||'')}</div></div>
    <div class="metric"><div class="m-lbl">Scored Accuracy</div><div class="m-val">${fmtPct(overall)}</div><div class="m-sub">${c}/${scored} correct (excl. unscorable)</div></div>
    <div class="metric"><div class="m-lbl">Outcomes</div><div class="m-val" style="font-size:1rem"><span class="tag ok">C ${c}</span><span class="tag bad">I ${i}</span><span class="tag warn">U ${u}</span></div><div class="m-sub">${total} cells, ${ms.length} models × ${ps.length} prompts</div></div>
    <div class="metric"><div class="m-lbl">Ranking Reversals vs ${esc(s.baseline_prompt||'P0_BASE')}</div><div class="m-val">${esc(tot.pairwise_ranking_reversals_vs_baseline ?? 0)}</div><div class="m-sub">pairwise (prompt winner changes)</div></div>
  </div>`;

  html += explainAnalysis(s);

  // sensitivity per model
  html += `<div class="anal-section"><h4>Prompt Sensitivity by Model</h4><div class="table-wrap"><table class="mini-table"><thead><tr><th>Model</th><th>Mean</th><th>Std</th><th>Variance</th><th>Min</th><th>Max</th><th>Range (sensitivity)</th><th>Baseline Δ (P0)</th></tr></thead><tbody>`;
  ms.forEach(m=>{
    const sm=sens[m]||{}, sum=sm.summary_across_prompts||{}, diffs=sm.difference_vs_baseline||{};
    const dtxt=ps.map(p=>`${esc(p)}: ${diffs[p]==null?'—':((diffs[p]>=0?'+':'')+fmtPct(diffs[p]))}`).join(' · ');
    html += `<tr><td><b>${esc(m)}</b></td><td>${fmtPct(sum.mean)}</td><td>${fmtPct(sum.std)}</td><td>${fmtNum(sum.variance,4)}</td><td>${fmtPct(sum.min)}</td><td>${fmtPct(sum.max)}</td><td><b>${fmtPct(sm.prompt_sensitivity_range)}</b></td><td style="font-size:.8rem;color:var(--muted)">${dtxt}</td></tr>`;
  });
  html += `</tbody></table></div><div class="muted" style="margin-top:6px;font-size:.85rem">Higher range/std = more sensitive to prompt wording. Accuracy is over scored items only (UNSCORABLE excluded).</div></div>`;

  // accuracy matrix
  html += `<div class="anal-section"><h4>Accuracy by Model × Prompt (with Wilson 95% CI)</h4><div class="table-wrap"><table class="mini-table"><thead><tr><th>Model</th>${ps.map(p=>`<th>${esc(p)}</th>`).join('')}</tr></thead><tbody>`;
  ms.forEach(m=>{
    html += `<tr><td><b>${esc(m)}</b></td>`;
    ps.forEach(p=>{
      const cell=(pm[m]||{})[p]||{}; const a=cell.accuracy, ci=cell.accuracy_ci95;
      const ciTxt=ci?`<div class="muted" style="font-size:.75rem">CI [${fmtPct(ci.low)}, ${fmtPct(ci.high)}]</div>`:'';
      html += `<td><div style="display:flex;flex-direction:column;gap:4px"><div><b>${fmtPct(a)}</b> <span class="muted">(${cell.correct||0}/${cell.scored||0}, U:${cell.unscorable||0})</span></div>${barHtml(a, a>=0.75?'good':a>=0.5?'':'warn')}${ciTxt}</div></td>`;
    });
    html += `</tr>`;
  });
  html += `</tbody></table></div></div>`;

  // rankings and reversals
  html += `<div class="anal-section"><h4>Rankings per Prompt & Reversals vs ${esc(s.baseline_prompt||'P0_BASE')}</h4><div class="table-wrap"><table class="mini-table"><thead><tr><th>Prompt</th><th>Rank 1 (best)</th><th>Rank 2</th><th>Reversal vs baseline</th><th>Spearman ρ</th><th>Kendall τ</th></tr></thead><tbody>`;
  ps.forEach(p=>{
    const r=ranks[p]||{}; const order=r.order||[]; const entries=r.entries||[];
    const accOf=id=>{ const e=entries.find(x=>x.model_id===id); return e?fmtPct(e.accuracy):'—'; };
    const revObj=(rev||[]).find(x=>x.prompt===p);
    let revCell = p===s.baseline_prompt ? '<span class="tag">baseline</span>' : '<span class="tag ok">no</span>';
    if(revObj){ revCell = revObj.pairwise_reversals_count>0 ? `<span class="tag bad">yes (${revObj.pairwise_reversals_count})</span>` : '<span class="tag ok">no</span>'; }
    const sp = revObj?revObj.spearman_rho_vs_baseline:null, kt=revObj?revObj.kendall_tau_vs_baseline:null;
    const spTxt = p===s.baseline_prompt?'—':(sp?fmtNum(sp.rho,3):'—');
    const ktTxt = p===s.baseline_prompt?'—':(kt?fmtNum(kt.tau,3):'—');
    html += `<tr><td><b>${esc(p)}</b></td><td>${esc(order[0]||'—')} <span class="muted">${accOf(order[0])}</span></td><td>${esc(order[1]||'—')} <span class="muted">${accOf(order[1])}</span></td><td>${revCell}</td><td>${spTxt}</td><td>${ktTxt}</td></tr>`;
  });
  html += `</tbody></table></div>`;
  const revDetails=(rev||[]).filter(x=>(x.pairwise_reversals_count||0)>0);
  if(revDetails.length){
    html += `<div style="margin-top:8px;font-size:.9rem">${revDetails.map(x=>`<div><span class="tag bad">${esc(x.prompt)}</span> reversal: ${esc((x.pairwise_reversals[0]?.pair||[]).join(' ↔ '))} (baseline ranks ${esc((x.pairwise_reversals[0]?.baseline||[]).join(','))} → ${esc((x.pairwise_reversals[0]?.current||[]).join(','))})</div>`).join('')}</div>`;
  }
  html += `<div class="muted" style="margin-top:6px;font-size:.85rem">Spearman/Kendall compare model-rank vectors vs baseline; with 2 models values are ±1 and p-values can be uninformative.</div></div>`;

  html += `<div class="anal-section"><h4>Notes & Artifacts</h4><div class="explain"><ul>
    <li><b>CI method:</b> ${esc((s.uncertainty||{}).ci_method||'Wilson 95%')}</li>
    <li><b>Correlation note:</b> ${esc((s.uncertainty||{}).correlation_note||'')}</li>
    <li><b>Source evaluation:</b> <span style="font-family:var(--mono);font-size:.8rem">${esc(s.source_evaluation||'')}</span></li>
    <li><b>Analysis file:</b> <span style="font-family:var(--mono);font-size:.8rem">${esc((data.path||''))}</span></li>
  </ul></div></div>`;

  html += `</div>`;
  el.innerHTML = html;
}

async function loadAnalysisDetail() {
  const id = ($('#anal-id')||{}).value?.trim(); const out=$('#anal-detail'); const vis=$('#anal-visual');
  if(!out) return;
  if(!id){ out.textContent='Enter a run_id.'; if(vis) vis.innerHTML='<div class="muted">Enter a run_id.</div>'; return; }
  out.textContent='Loading…'; if(vis) vis.innerHTML='<div class="muted">Loading analysis…</div>';
  try {
    const d=await api(`/api/analysis/${encodeURIComponent(id)}`);
    out.textContent=JSON.stringify(d,null,2);
    renderAnalysisView(d);
  } catch(e){ out.textContent='Error: '+e; if(vis) vis.innerHTML=`<div class="err">${esc(String(e))}</div>`; }
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.nav[data-page]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault(); const p=a.dataset.page; location.hash=p; showPage(p);}));
  const allowed=['dashboard','datasets','models','prompts','experiments','evaluation','analysis'];
  window.addEventListener('hashchange', ()=>{ const p=(location.hash||'#dashboard').replace('#','')||'dashboard'; showPage(allowed.includes(p)?p:'dashboard'); });
  $('#btn-ds').addEventListener('click', loadDatasets);
  $('#ds-key').addEventListener('change', fillSplits);
  $('#btn-info').addEventListener('click', loadInfo);
  $('#btn-sample').addEventListener('click', loadSample);
  $('#btn-man').addEventListener('click', createManifest);
  $('#btn-mans').addEventListener('click', loadManifests);
  if ($('#btn-models')) $('#btn-models').addEventListener('click', loadModels);
  if ($('#btn-model-test')) $('#btn-model-test').addEventListener('click', testModel);
  if ($('#btn-prompts')) $('#btn-prompts').addEventListener('click', loadPrompts);
  if ($('#btn-exp-reload')) $('#btn-exp-reload').addEventListener('click', loadExpOptions);
  if ($('#btn-run-exp')) $('#btn-run-exp').addEventListener('click', runExperiment);
  if ($('#btn-runs')) $('#btn-runs').addEventListener('click', loadRuns);
  if ($('#btn-run-get')) $('#btn-run-get').addEventListener('click', loadRunDetail);
  if ($('#btn-eval-reload')) $('#btn-eval-reload').addEventListener('click', loadEvalOptions);
  if ($('#btn-run-eval')) $('#btn-run-eval').addEventListener('click', runEvaluation);
  if ($('#btn-evals')) $('#btn-evals').addEventListener('click', loadEvaluations);
  if ($('#btn-eval-get')) $('#btn-eval-get').addEventListener('click', loadEvaluationDetail);
  if ($('#btn-eval-rows')) $('#btn-eval-rows').addEventListener('click', ()=>loadEvaluationRows());
  ['eval-f-outcome','eval-f-model','eval-f-prompt'].forEach(id=>{ const el=$('#'+id); if(el) el.addEventListener('change', ()=>loadEvaluationRows()); });
  if ($('#eval-f-q')) $('#eval-f-q').addEventListener('keydown', (e)=>{ if(e.key==='Enter') loadEvaluationRows(); });
  if ($('#btn-anal-reload')) $('#btn-anal-reload').addEventListener('click', loadAnalOptions);
  if ($('#btn-run-anal')) $('#btn-run-anal').addEventListener('click', runAnalysis);
  if ($('#btn-anals')) $('#btn-anals').addEventListener('click', loadAnalyses);
  if ($('#btn-anal-get')) $('#btn-anal-get').addEventListener('click', loadAnalysisDetail);
  const init=(location.hash||'#dashboard').replace('#','');
  showPage(allowed.includes(init)?init:'dashboard'); loadSystem(); loadDatasets(); loadManifests(); loadModels(); loadPrompts(); loadExpOptions(); loadRuns(); loadEvalOptions(); loadEvaluations(); loadAnalOptions(); loadAnalyses();
});
