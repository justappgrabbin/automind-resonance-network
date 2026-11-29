const state = { status:null, residents:[], predictions:[], network:{nodes:[],edges:[]}, models:{}, sources:{}, view:'network', selectedResident:null, cultivationResident:null, cultivation:null, dailyResident:null, logs:[], dailyTags:['clarity','friction','creativity','connection','renewal','transformation','balance','insight','flow','resistance','breakthrough','harmony','challenge','growth','peace'], selectedDailyTags:new Set(), pods:[], selectedPodId:null, podMessages:[], play:null };
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let toastTimer;
function toast(message){ const el=$('#toast'); el.textContent=message; el.classList.add('visible'); clearTimeout(toastTimer); toastTimer=setTimeout(()=>el.classList.remove('visible'),4200); }
async function api(path, options={}){
  const response=await fetch(path,{headers:{'Content-Type':'application/json'},...options});
  const data=await response.json().catch(()=>({detail:'The server returned no JSON response.'}));
  if(!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
  return data;
}
function post(path,body){return api(path,{method:'POST',body:JSON.stringify(body)});}
function switchView(name){
  state.view=name;
  for(const view of ['network','ideas','daily','cultivation','experiments']){
    const section=$(`#${view}View`); section.hidden=view!==name; section.classList.toggle('active',view===name);
  }
  $$('[data-view-target]').forEach(button=>button.classList.toggle('active',button.dataset.viewTarget===name));
  if(name==='cultivation')refreshCultivation().catch(error=>toast(error.message));
  if(name==='daily')refreshDaily().catch(error=>toast(error.message));
  window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
}
async function refresh(){
  const [status,residents,predictions,network,modelData,sourceData,podData]=await Promise.all([
    api('/api/status'),api('/api/residents'),api('/api/predictions'),api('/api/network'),api('/api/models'),api('/api/sources'),api('/api/pods')
  ]);
  Object.assign(state,{status,residents:residents.residents,predictions:predictions.predictions,network,models:modelData.models,sources:sourceData.sources,pods:podData.pods});
  renderStatus();renderModels();renderSources();renderResidents();renderNetwork();renderPredictions();renderExperiences();renderDaily();renderPods();
  await Promise.all([refreshCultivation(),refreshDaily(),refreshPods()]);
}
function renderStatus(){
  const ideasReady=state.status.ideas_model_ready,coderReady=state.status.coder_model_ready;
  $('#engineStatus').textContent=ideasReady?state.status.ideas_provider:'Local Qwen · weights not ready';
  $('#ideaMode').textContent=ideasReady?`${state.status.ideas_provider} runs on this device. ${coderReady?'Adaptive tree search is ready.':'Install the coder model for adaptive tree search.'}`:'Submitting an idea starts the tiny Qwen download; until it finishes, drafts are explicitly deterministic and make no model-call claim. OpenAI is not required.';
  $('#treeSearchButton').disabled=!coderReady;
  $('#treeSearchButton').title=coderReady?`Run original AutoMind search with ${state.status.coder_provider}`:'Install and enable the local Qwen coder model below';
  $('#sourceCommit').textContent=`Original AutoMind · ${state.status.source_commit}`;
  $('#experimentCount').textContent=state.predictions.length;
  $('#predictionCount').textContent=`${state.predictions.length} records`;
}
let modelTimer;
function renderModels(){
  const list=$('#modelList');list.replaceChildren();
  for(const [id,model] of Object.entries(state.models)){
    const row=document.createElement('div');row.className='model-row';
    const heading=document.createElement('div');heading.className='model-heading';
    const toggle=document.createElement('input');toggle.type='checkbox';toggle.checked=model.on;toggle.id=`model-${id}`;toggle.setAttribute('aria-label',`Enable ${model.name}`);
    toggle.disabled=model.download.state==='downloading';
    toggle.addEventListener('change',async()=>{toggle.disabled=true;try{await configureModel({id,on:toggle.checked});}catch(error){toast(error.message);await refreshModels();}});
    const label=document.createElement('label');label.htmlFor=toggle.id;label.textContent=model.name;
    heading.append(toggle,label);row.append(heading);
    const meta=document.createElement('p');meta.className='model-meta';meta.textContent=`${model.task} · ${model.size} · ${model.installed?'installed':model.download.state==='downloading'?'downloading…':model.download.state==='error'?'download failed':'not installed'}`;row.append(meta);
    if(model.download.error){const error=document.createElement('p');error.className='model-error';error.textContent=model.download.error;row.append(error);}
    const action=document.createElement('button');action.type='button';action.className='text-action';action.textContent=model.installed?'Uninstall weights':'Install now';action.disabled=model.download.state==='downloading';
    action.addEventListener('click',async()=>{action.disabled=true;try{await configureModel(model.installed?{id,uninstall:true}:{id,install:true});}catch(error){toast(error.message);await refreshModels();}});
    row.append(action);list.append(row);
  }
  clearTimeout(modelTimer);
  if(Object.values(state.models).some(model=>model.download.state==='downloading'))modelTimer=setTimeout(refreshModels,3000);
}
async function refreshModels(){const data=await api('/api/models');state.models=data.models;renderModels();const status=await api('/api/status');state.status=status;renderStatus();}
async function configureModel(payload){const data=await post('/api/models',payload);state.models=data.models;renderModels();const status=await api('/api/status');state.status=status;renderStatus();toast(payload.uninstall?'Local weights removed.':payload.on===false?'Model switched off.':payload.install?'Download started; the original local fallback remains available.':'Model enabled; download starts if needed.');}
function renderSources(){
  const list=$('#sourceList');list.replaceChildren();
  for(const [id,source] of Object.entries(state.sources)){
    const row=document.createElement('div');row.className='source-row';
    const heading=document.createElement('div');heading.className='model-heading';
    const consent=document.createElement('input');consent.type='checkbox';consent.checked=source.external_allowed;consent.id=`source-${id}`;consent.setAttribute('aria-label',`Allow external refresh for ${id}`);
    consent.addEventListener('change',async()=>{consent.disabled=true;try{await post(`/api/sources/${id}/permission`,{external_allowed:consent.checked});await refreshSources();toast(consent.checked?`External refresh allowed for ${id}. Embedded originals remain unchanged.`:`External access denied for ${id}.`);}catch(error){toast(error.message);await refreshSources();}});
    const label=document.createElement('label');label.htmlFor=consent.id;label.textContent=id;heading.append(consent,label);row.append(heading);
    const meta=document.createElement('p');meta.className='model-meta';meta.textContent=`embedded · ${source.commit.slice(0,12)} · external ${source.external_allowed?'allowed by consent':'denied'}`;row.append(meta);
    const actions=document.createElement('div');actions.className='source-actions';
    const terms=document.createElement('button');terms.type='button';terms.className='text-action';terms.textContent='Read license & terms';terms.addEventListener('click',async()=>{try{await showSourceTerms(id);}catch(error){toast(error.message);}});actions.append(terms);
    const refreshButton=document.createElement('button');refreshButton.type='button';refreshButton.className='text-action';refreshButton.textContent='Refresh external snapshot';refreshButton.disabled=!source.external_allowed;refreshButton.addEventListener('click',async()=>{refreshButton.disabled=true;try{const result=await post(`/api/sources/${id}/refresh`,{});await refreshSources();toast(`External archive stored in container data · ${result.bytes} bytes. Original untouched.`);}catch(error){toast(error.message);await refreshSources();}});actions.append(refreshButton);
    row.append(actions);list.append(row);
  }
}
async function refreshSources(){const data=await api('/api/sources');state.sources=data.sources;renderSources();}
async function showSourceTerms(id){
  const data=await api(`/api/sources/${id}/terms`);const dialog=$('#termsDialog');$('#termsTitle').textContent=`${id} · bundled notices`;
  const content=$('#termsContent');content.replaceChildren();
  for(const doc of data.documents){const heading=document.createElement('h3');heading.textContent=doc.name;const pre=document.createElement('pre');pre.textContent=doc.text;content.append(heading,pre);}
  dialog.showModal();
}
function residentOptions(includeAll=false){
  const values=state.residents.map(r=>`<option value="${esc(r.id)}">${esc(r.name)} · ${esc(r.chart.location.resolved)}</option>`).join('');
  return (includeAll?'<option value="all">All residents</option>':'')+values;
}
function renderResidents(){
  const previous=$('#ideaResident').value;
  $('#ideaResident').innerHTML=residentOptions()||'<option value="">Add a resident first</option>';
  $('#experimentResident').innerHTML=residentOptions(true)||'<option value="all">All residents</option>';
  $('#cultivationResident').innerHTML=residentOptions()||'<option value="">Add a resident first</option>';
  $('#dailyResident').innerHTML=residentOptions()||'<option value="">Add a resident first</option>';
  if(state.residents.some(r=>r.id===previous)) $('#ideaResident').value=previous;
  const requested=state.cultivationResident||state.selectedResident||$('#cultivationResident').value;
  state.cultivationResident=state.residents.some(r=>r.id===requested)?requested:(state.residents[0]?.id||null);
  if(state.cultivationResident)$('#cultivationResident').value=state.cultivationResident;
  const dailyRequested=state.dailyResident||state.selectedResident||$('#dailyResident').value;
  state.dailyResident=state.residents.some(r=>r.id===dailyRequested)?dailyRequested:(state.residents[0]?.id||null);
  if(state.dailyResident)$('#dailyResident').value=state.dailyResident;
}
function svgElement(name,attributes={}){const el=document.createElementNS('http://www.w3.org/2000/svg',name);for(const [key,value] of Object.entries(attributes))el.setAttribute(key,value);return el;}
function renderNetwork(){
  const svg=$('#networkSvg');svg.replaceChildren();
  const mobile=window.innerWidth<768,width=mobile?400:900,centerX=width/2;
  svg.setAttribute('viewBox',`0 0 ${width} 520`);
  const nodes=state.network.nodes;$('#networkEmpty').hidden=nodes.length>0;
  const positions={};
  nodes.forEach((node,index)=>{
    if(nodes.length===1){positions[node.id]={x:centerX,y:260};return;}
    const angle=-Math.PI/2+index*2*Math.PI/nodes.length;
    const radiusX=mobile?Math.min(130,nodes.length<4?105:130):(nodes.length<4?210:320), radiusY=nodes.length<4?150:190;
    positions[node.id]={x:centerX+Math.cos(angle)*radiusX,y:260+Math.sin(angle)*radiusY};
  });
  for(const edge of state.network.edges){
    const a=positions[edge.source],b=positions[edge.target];
    const line=svgElement('line',{x1:a.x,y1:a.y,x2:b.x,y2:b.y,class:'network-edge'});
    const title=svgElement('title');title.textContent=`Shared gates: ${edge.shared_gates.join(', ')||'none'}; Jaccard overlap ${edge.overlap}`;line.append(title);svg.append(line);
  }
  for(const node of nodes){
    const p=positions[node.id],group=svgElement('g',{class:`network-node${state.selectedResident===node.id?' selected':''}`,transform:`translate(${p.x},${p.y})`,tabindex:'0',role:'button','aria-label':`Inspect ${node.name}`});
    group.append(svgElement('circle',{r:38}));
    const initial=svgElement('text',{y:8,class:'node-initial'});initial.textContent=node.name.slice(0,1).toUpperCase();group.append(initial);
    const label=svgElement('text',{y:62});label.textContent=node.name;group.append(label);
    const inspect=()=>{state.selectedResident=node.id;renderInspector(node.id);renderNetwork();};
    group.addEventListener('click',inspect);group.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();inspect();}});
    svg.append(group);
  }
}
function renderInspector(id){
  const resident=state.residents.find(r=>r.id===id);if(!resident)return;
  const coordinates=['Sun','Earth','Moon'].map(planet=>{
    const c=resident.chart.personality[planet];return `<tr><td>${planet}</td><td>${c.gate}.${c.line}.${c.color}.${c.tone}.${c.base}</td><td>${esc(c.zodiac)}</td><td>${c.house}</td></tr>`;
  }).join('');
  const links=state.network.edges.filter(e=>e.source===id||e.target===id).map(e=>{
    const otherId=e.source===id?e.target:e.source;const other=state.network.nodes.find(n=>n.id===otherId);
    return `<p>${esc(other?.name||'Resident')}: shared gates ${e.shared_gates.join(', ')||'none'}.</p>`;
  }).join('');
  $('#residentInspector').innerHTML=`<p class="index-label">COORDINATE INSPECTOR</p><h2>${esc(resident.name)}</h2><p>${esc(resident.chart.location.resolved)} · ${esc(resident.chart.location.timezone)}</p><table class="coordinate-table"><thead><tr><th>Planet</th><th>Gate.Line.Color.Tone.Base</th><th>Zodiac</th><th>House</th></tr></thead><tbody>${coordinates}</tbody></table>${links||'<p>No network links yet.</p>'}`;
}
function basisText(basis){
  if(basis.coordinate){const c=basis.coordinate;return `${esc(basis.layer)} ${esc(basis.planet)} · gate ${c.gate}.${c.line}.${c.color}.${c.tone}.${c.base}`;}
  return esc(basis.source||'idea-derived');
}
function renderPredictions(){
  const ledger=$('#predictionLedger');
  ledger.innerHTML=state.predictions.length?state.predictions.map(p=>{
    const status=p.outcome?`<span class="status ${p.outcome.status}">${esc(p.outcome.status)}</span>`:'<span class="status">Awaiting observation</span>';
    return `<article class="prediction-row"><div><p class="prediction-statement">${esc(p.statement)}</p><p class="prediction-meta">Recorded ${esc(p.created_at)} · SHA-256 ${esc(p.immutable_hash.slice(0,12))}</p></div><p class="prediction-meta prediction-basis">${basisText(p.basis)}</p><div>${status}${p.outcome?`<p class="prediction-meta">${esc(p.outcome.summary)}</p>`:''}</div></article>`;
  }).join(''):'<div class="empty-inline"><p>No predictions yet. Add a resident or submit an idea.</p></div>';
}
function renderExperiences(){
  const filter=$('#experimentResident').value||'all';
  const predictions=state.predictions.filter(p=>filter==='all'||p.resident_id===filter);
  $('#experienceList').innerHTML=predictions.length?predictions.map(p=>{
    const resident=state.residents.find(r=>r.id===p.resident_id);
    return `<article class="experience-row"><div><p class="index-label">${esc(resident?.name||'Resident')} / ${esc(p.experience.kind)}</p><h3>${esc(p.experience.title)}</h3><p>${esc(p.statement)}</p></div><div class="experience-actions"><button class="play-button" data-play="${esc(p.id)}">${p.outcome?'Run again':'Play experience'}</button>${p.outcome?`<span class="status ${p.outcome.status}">${esc(p.outcome.status)}</span>`:''}</div></article>`;
  }).join(''):'<p>No experiences match this filter.</p>';
  $$('[data-play]').forEach(button=>button.addEventListener('click',()=>startExperience(button.dataset.play)));
}
async function refreshCultivation(){
  if(!state.cultivationResident){state.cultivation=null;renderCultivation();return;}
  const residentId=state.cultivationResident;
  const data=await api(`/api/cultivation/${residentId}`);
  if(state.cultivationResident!==residentId)return;
  state.cultivation=data;renderCultivation();
}
function renderCultivation(){
  const data=state.cultivation,hasResident=Boolean(state.cultivationResident);
  $('#cultivationEmpty').hidden=hasResident;$('#cultivationContent').hidden=!data;$('#cultivationRoadmap').hidden=!data;
  if(!data)return;
  const profile=data.profile;
  $('#cultivationEnabled').checked=profile.enabled;$('#cultivationInitialLayer').value=String(profile.initial_layer);
  for(const [id,key] of [['cultivationNorthStar','north_star'],['cultivationQuarterGoal','quarter_goal'],['cultivationCurrentPattern','current_pattern'],['cultivationRiskSignal','risk_signal'],['cultivationSoundingBoard','sounding_board']])$(`#${id}`).value=profile[key]||'';
  const runtime=data.runtime,lastTick=runtime.last_tick?new Date(runtime.last_tick*1000).toLocaleString():'No review tick yet';
  const errors=Object.entries(runtime.errors||{});
  $('#cultivationRuntime').innerHTML=`<div class="runtime-state"><span class="status ${runtime.running?'supported':'contradicted'}">${runtime.running?'Worker running':'Worker stopped'}</span><span class="status ${profile.enabled?'supported':''}">${profile.enabled?'Resident opted in':'Resident opted out'}</span></div><p>Deterministic outcome-driven policy. No model call is claimed for cultivation decisions.</p><p class="prediction-meta">Review interval ${esc(runtime.interval_seconds)}s · last tick ${esc(lastTick)}</p>${errors.length?`<div class="runtime-errors">${errors.map(([id,error])=>`<p>${esc(id)}: ${esc(error)}</p>`).join('')}</div>`:''}`;
  const current=data.current_prediction;
  $('#cultivationCurrent').innerHTML=current?`<p class="index-label">LAYER ${current.basis.layer} · ${esc(current.basis.layer_name)} / DOSE ${current.basis.dose}</p><h3>${esc(current.experience.title)}</h3><p class="prediction-statement">${esc(current.statement)}</p><p class="prediction-meta">Recorded ${esc(current.created_at)} · immutable SHA-256 ${esc(current.immutable_hash.slice(0,12))}</p><p>${esc(current.experience.config.instructions)}</p><button class="play-button" id="playCultivationButton" type="button">Play current practice</button>`:`<p>${profile.enabled?'Run a review to prerecord the next practice. No observation will be created by the system.':'Enable autonomous follow-through and save the profile to prerecord the first practice.'}</p>`;
  if(current)$('#playCultivationButton').addEventListener('click',()=>startExperience(current.id));
  const activeLayer=current?.basis.layer||data.cycles[0]?.layer;
  $('#cultivationLayers').innerHTML=data.layers.map(layer=>`<article class="layer-row${layer.layer===activeLayer?' active':''}"><span class="layer-number">0${layer.layer}</span><div><h3>${esc(layer.name)}</h3><p>${esc(layer.title)}</p></div><span class="status">${layer.layer===activeLayer?'Current':'Available'}</span></article>`).join('');
  $('#cultivationCycles').innerHTML=data.cycles.length?data.cycles.map(cycle=>{const decision=cycle.decision||{};const provenance=decision.source_provenance;return `<article class="cycle-row"><div class="cycle-meta"><span class="status ${cycle.status==='experience_prerecorded'?'supported':''}">${esc(cycle.status.replaceAll('_',' '))}</span><p class="prediction-meta">${esc(cycle.trigger_source)} · ${esc(cycle.created_at)}</p></div><div><p>${esc(decision.reason||'Review recorded.')}</p><p class="prediction-meta">Layer ${esc(cycle.layer??'—')} · dose ${esc(cycle.dose??'—')}${provenance?` · evidence ${provenance.evidence_verified?'verified':'not verified'} · Cabinet ${esc((provenance.decision_cabinet_knowledge_ids||[]).length)} · Sage ${esc(provenance.sage_coach_skill||'none')}`:''}</p></div></article>`;}).join(''):'<div class="empty-inline"><p>No autonomous decisions yet. Saving an enabled profile starts the first review.</p></div>';
}
function localDateValue(){const now=new Date();now.setMinutes(now.getMinutes()-now.getTimezoneOffset());return now.toISOString().slice(0,10);}
function renderDailyTags(){
  $('#dailyTagList').innerHTML=state.dailyTags.map(tag=>`<button class="tag-button${state.selectedDailyTags.has(tag)?' selected':''}" type="button" data-daily-tag="${esc(tag)}" aria-pressed="${state.selectedDailyTags.has(tag)}">${esc(tag)}</button>`).join('');
  $$('[data-daily-tag]').forEach(button=>button.addEventListener('click',()=>{
    const tag=button.dataset.dailyTag;
    if(state.selectedDailyTags.has(tag))state.selectedDailyTags.delete(tag);else state.selectedDailyTags.add(tag);
    renderDailyTags();
  }));
}
function populateDailyForm(){
  if(!$('#dailyLogDate').value)$('#dailyLogDate').value=localDateValue();
  const log=state.logs.find(item=>item.log_date===$('#dailyLogDate').value);
  $('#resonanceScore').value=String(log?.resonance_score??2);$('#moodScore').value=String(log?.mood_score??2);
  $('#resonanceScoreValue').textContent=`${log?.resonance_score??2} / 4`;$('#moodScoreValue').textContent=`${log?.mood_score??2} / 4`;
  $('#dailyNote').value=log?.note||'';state.selectedDailyTags=new Set(log?.selected_tags||[]);
  $('#dailySaveState').textContent=log?'Saved record · editing':'New record';
  renderDailyTags();
}
function renderDaily(){
  const hasResident=Boolean(state.dailyResident);$('#dailyEmpty').hidden=hasResident;$('#dailyContent').hidden=!hasResident;
  if(!hasResident)return;
  $('#dailyLogCount').textContent=`${state.logs.length} record${state.logs.length===1?'':'s'}`;
  $('#dailyLogHistory').innerHTML=state.logs.length?state.logs.map(log=>`<article class="daily-log-row"><div class="daily-log-top"><div><p class="index-label">${esc(log.log_date)}</p><h3>Resonance ${esc(log.resonance_score)} / 4 · Mood ${esc(log.mood_score)} / 4</h3></div><button class="text-action" type="button" data-log-date="${esc(log.log_date)}">Edit</button></div>${log.note?`<p class="daily-log-note">${esc(log.note)}</p>`:'<p class="daily-log-note muted">No reflection note recorded.</p>'}${log.selected_tags.length?`<div class="log-tag-list">${log.selected_tags.map(tag=>`<span>${esc(tag)}</span>`).join('')}</div>`:''}<p class="prediction-meta">Created ${esc(log.created_at)} · updated ${esc(log.updated_at)}</p></article>`).join(''):'<div class="empty-inline"><p>No check-ins for this resident yet. The first saved record will appear here.</p></div>';
  $$('[data-log-date]').forEach(button=>button.addEventListener('click',()=>{$('#dailyLogDate').value=button.dataset.logDate;populateDailyForm();$('#dailyLogForm').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}));
  renderDailyTags();
}
async function refreshDaily({syncForm=false}={}){
  if(!state.dailyResident){state.logs=[];renderDaily();return;}
  const residentId=state.dailyResident,data=await api(`/api/logs/${residentId}`);
  if(state.dailyResident!==residentId)return;
  state.logs=data.logs;state.dailyTags=data.tags;renderDaily();if(syncForm)populateDailyForm();
}
function currentDailyResident(){return state.residents.find(resident=>resident.id===state.dailyResident);}
function renderPods(){
  const list=$('#podList');
  if(state.selectedPodId&&!state.pods.some(pod=>pod.id===state.selectedPodId)){state.selectedPodId=null;state.podMessages=[];}
  list.innerHTML=state.pods.length?state.pods.map(pod=>{
    const member=pod.members.some(item=>item.resident_id===state.dailyResident);
    return `<article class="pod-row${pod.id===state.selectedPodId?' selected':''}"><p class="index-label">${esc(pod.resonance_theme)}</p><h3>${esc(pod.name)}</h3><p>${esc(pod.description)}</p>${pod.guidance?`<p class="pod-guidance">${esc(pod.guidance)}</p>`:''}<p class="prediction-meta">${esc(pod.member_count)} member${pod.member_count===1?'':'s'} · ${esc(pod.message_count)} stored message${pod.message_count===1?'':'s'}</p><div class="pod-actions"><button class="text-action" type="button" data-pod-open="${esc(pod.id)}">${pod.id===state.selectedPodId?'Conversation open':'Open conversation'}</button>${member?'<span class="status supported">Joined</span>':`<button class="play-button" type="button" data-pod-join="${esc(pod.id)}">Join as ${esc(currentDailyResident()?.name||'resident')}</button>`}</div></article>`;
  }).join(''):'<div class="empty-inline"><p>No pods exist yet. Create the first real local pod; no sample members or messages will be added.</p></div>';
  $$('[data-pod-open]').forEach(button=>button.addEventListener('click',async()=>{state.selectedPodId=button.dataset.podOpen;renderPods();try{await refreshSelectedPod();}catch(error){toast(error.message);}}));
  $$('[data-pod-join]').forEach(button=>button.addEventListener('click',async()=>{button.disabled=true;try{await post(`/api/pods/${button.dataset.podJoin}/members`,{resident_id:state.dailyResident});state.selectedPodId=button.dataset.podJoin;await refreshPods();toast('Membership stored. You can now send a real local message.');}catch(error){toast(error.message);}finally{button.disabled=false;}}));
  renderPodConversation();
}
function renderPodConversation(){
  const pod=state.pods.find(item=>item.id===state.selectedPodId),panel=$('#podConversation');panel.hidden=!pod;if(!pod)return;
  const member=pod.members.some(item=>item.resident_id===state.dailyResident),resident=currentDailyResident();
  $('#podConversationMeta').innerHTML=`<p class="index-label">LOCAL POD / ACTUAL RECORDS</p><h2 id="podConversationTitle">${esc(pod.name)}</h2><p>${esc(pod.guidance||pod.description)}</p><div class="pod-member-list"><span>Members</span>${pod.members.map(item=>`<span>${esc(item.name)}</span>`).join('')}</div>`;
  $('#podMessages').innerHTML=state.podMessages.length?state.podMessages.map(message=>`<article class="pod-message"><p>${esc(message.message)}</p><p class="prediction-meta">${esc(message.resident_name)} · ${esc(new Date(message.created_at).toLocaleString())}</p></article>`).join(''):'<div class="empty-inline"><p>No messages yet. This pod starts empty.</p></div>';
  $('#podMessageForm').hidden=!member;$('#podJoinPrompt').hidden=member;$('#podMessageResident').textContent=resident?.name||'resident';
}
async function refreshSelectedPod(){
  if(!state.selectedPodId){state.podMessages=[];renderPodConversation();return;}
  const podId=state.selectedPodId,data=await api(`/api/pods/${podId}/messages`);
  if(state.selectedPodId!==podId)return;state.podMessages=data.messages;renderPodConversation();
}
async function refreshPods(){
  const data=await api('/api/pods');state.pods=data.pods;renderPods();await refreshSelectedPod();
}
async function startExperience(predictionId){
  const prediction=state.predictions.find(p=>p.id===predictionId);if(!prediction)return;
  try{
    const session=await post('/api/sessions',{resident_id:prediction.resident_id,experience_id:prediction.experience.id});
    state.play={prediction,session,round:0,startedAt:performance.now(),completed:false};
    $('#playTitle').textContent=prediction.experience.title;
    $('#playPrediction').textContent=`Prediction recorded before play: ${prediction.statement}`;
    $('#playResult').hidden=true;$('#choiceButtons').hidden=false;$('#playDialog').showModal();renderRound();
  }catch(error){toast(error.message);}
}
function renderRound(){
  const play=state.play;if(!play)return;const config=play.prediction.experience.config;
  $('#roundLabel').textContent=`Round ${play.round+1} of ${config.rounds}`;
  $('#playPrompt').textContent=config.prompts[play.round]||config.instructions;
  $('#playProgress').style.width=`${play.round/config.rounds*100}%`;
  $('#choiceButtons').innerHTML=config.options.map(option=>`<button class="choice-button" data-choice="${esc(option)}">${esc(option)}</button>`).join('');
  $$('[data-choice]').forEach(button=>button.addEventListener('click',()=>recordChoice(button.dataset.choice)));
}
async function recordChoice(option){
  const play=state.play;if(!play)return;
  $$('[data-choice]').forEach(button=>button.disabled=true);
  const elapsed=Math.round(performance.now()-play.startedAt);
  try{
    await post(`/api/sessions/${play.session.id}/events`,{sequence:play.round,event_type:'choice',payload:{option,round:play.round+1,elapsed_ms:elapsed},client_time:new Date().toISOString()});
    play.round+=1;play.startedAt=performance.now();
    if(play.round<play.prediction.experience.config.rounds){renderRound();return;}
    const outcome=await post(`/api/sessions/${play.session.id}/complete`,{});play.completed=true;
    $('#choiceButtons').hidden=true;$('#playPrompt').textContent='Session complete. The observation is now attached to the original prediction.';
    $('#roundLabel').textContent='Observed result';$('#playProgress').style.width='100%';
    const cultivationNext=play.prediction.basis.source==='mylife-autonomous-cultivation';
    const result=$('#playResult');result.hidden=false;result.innerHTML=`<h3>${esc(outcome.status)}</h3><p>${esc(outcome.summary)}</p><div class="result-actions"><button class="text-action" id="resultLedgerButton">Open prediction ledger</button>${cultivationNext?'<button class="text-action" id="resultCultivationButton">See autonomous next step</button>':''}</div>`;
    $('#resultLedgerButton').addEventListener('click',()=>{$('#playDialog').close();switchView('ideas');});
    if(cultivationNext)$('#resultCultivationButton').addEventListener('click',()=>{$('#playDialog').close();switchView('cultivation');});
    await refresh();
  }catch(error){toast(error.message);$$('[data-choice]').forEach(button=>button.disabled=false);}
}
function openResidentForm(){if(!$('#residentDialog').open)$('#residentForm').reset();$('#residentDialog').showModal();$('#residentName').focus();}
$$('[data-view-target]').forEach(button=>button.addEventListener('click',()=>switchView(button.dataset.viewTarget)));
$('#addResidentButton').addEventListener('click',openResidentForm);$('#emptyAddButton').addEventListener('click',openResidentForm);
$$('[data-close]').forEach(button=>button.addEventListener('click',()=>document.getElementById(button.dataset.close).close()));
$('#closePlayButton').addEventListener('click',()=>$('#playDialog').close());
$$('dialog').forEach(dialog=>dialog.addEventListener('click',event=>{if(event.target===dialog){const rect=dialog.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)dialog.close();}}));
$('#experimentResident').addEventListener('change',renderExperiences);
$('#cultivationResident').addEventListener('change',async event=>{state.cultivationResident=event.target.value||null;state.cultivation=null;renderCultivation();try{await refreshCultivation();}catch(error){toast(error.message);}});
$('#cultivationAddButton').addEventListener('click',openResidentForm);
$('#cultivationForm').addEventListener('submit',async event=>{
  event.preventDefault();if(!state.cultivationResident){openResidentForm();return;}
  const button=$('#saveCultivationButton');button.disabled=true;button.textContent='Saving evidence & reviewing…';
  const values=Object.fromEntries(new FormData(event.target).entries());
  values.enabled=$('#cultivationEnabled').checked;values.initial_layer=Number(values.initial_layer);
  try{
    await api(`/api/cultivation/${state.cultivationResident}`,{method:'PUT',body:JSON.stringify(values)});
    await refresh();toast(values.enabled?'Profile saved. The current practice awaits your observation; nothing was self-completed.':'Profile saved. Autonomous follow-through is off; existing records remain intact.');
  }catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Save profile & review next practice';}
});
$('#runCultivationButton').addEventListener('click',async()=>{
  if(!state.cultivationResident)return;const button=$('#runCultivationButton');button.disabled=true;
  try{await post(`/api/cultivation/${state.cultivationResident}/cycle`,{});await refresh();toast(state.cultivation?.profile.enabled?'Review recorded. An open prediction was kept, or the next one was prerecorded.':'Review returned without acting because this resident is opted out.');}
  catch(error){toast(error.message);}finally{button.disabled=false;}
});
$('#dailyAddButton').addEventListener('click',openResidentForm);
$('#dailyResident').addEventListener('change',async event=>{state.dailyResident=event.target.value||null;state.logs=[];renderDaily();renderPods();try{await refreshDaily({syncForm:true});await refreshSelectedPod();}catch(error){toast(error.message);}});
$('#dailyLogDate').addEventListener('change',populateDailyForm);
for(const [inputId,outputId] of [['resonanceScore','resonanceScoreValue'],['moodScore','moodScoreValue']])$(`#${inputId}`).addEventListener('input',event=>{$(`#${outputId}`).textContent=`${event.target.value} / 4`;});
$('#dailyLogForm').addEventListener('submit',async event=>{
  event.preventDefault();if(!state.dailyResident){openResidentForm();return;}
  const button=$('#saveDailyLogButton');button.disabled=true;button.textContent='Storing observation & reviewing…';
  try{
    const result=await api(`/api/logs/${state.dailyResident}`,{method:'PUT',body:JSON.stringify({log_date:$('#dailyLogDate').value,resonance_score:Number($('#resonanceScore').value),mood_score:Number($('#moodScore').value),note:$('#dailyNote').value,selected_tags:[...state.selectedDailyTags]})});
    state.logs=result.logs;renderDaily();populateDailyForm();await refreshCultivation();toast('Daily check-in stored locally. Cultivation reviewed it without creating a human outcome.');
  }catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Save daily check-in';}
});
$('#togglePodComposer').addEventListener('click',()=>{const form=$('#podComposer'),open=form.hidden;form.hidden=!open;$('#togglePodComposer').setAttribute('aria-expanded',String(open));$('#togglePodComposer').textContent=open?'Close pod form':'Create a pod';if(open)$('#podName').focus();});
$('#podComposer').addEventListener('submit',async event=>{
  event.preventDefault();if(!state.dailyResident){openResidentForm();return;}const button=$('#createPodButton');button.disabled=true;button.textContent='Creating local pod…';
  try{const values=Object.fromEntries(new FormData(event.target).entries());const pod=await post('/api/pods',{...values,resident_id:state.dailyResident});state.selectedPodId=pod.id;event.target.reset();event.target.hidden=true;$('#togglePodComposer').setAttribute('aria-expanded','false');$('#togglePodComposer').textContent='Create a pod';await refreshPods();toast('Pod created with you as its only first member. No demo content added.');}catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Create local pod';}
});
$('#podMessageForm').addEventListener('submit',async event=>{
  event.preventDefault();if(!state.selectedPodId)return;const button=$('#sendPodMessageButton');button.disabled=true;button.textContent='Storing message…';
  try{await post(`/api/pods/${state.selectedPodId}/messages`,{resident_id:state.dailyResident,message:$('#podMessage').value});$('#podMessage').value='';await refreshPods();toast('Message stored in the local pod.');}catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Store message';}
});
$('#residentForm').addEventListener('submit',async event=>{
  event.preventDefault();const button=$('#createResidentButton');button.disabled=true;button.textContent='Calculating full coordinate record…';
  const form=new FormData(event.target);
  try{
    const result=await post('/api/residents',Object.fromEntries(form.entries()));
    await refresh();state.selectedResident=result.resident.id;renderInspector(result.resident.id);renderNetwork();
    $('#residentDialog').close();toast(`Resident created with ${result.initial_designs.length} prerecorded predictions.`);switchView('ideas');
  }catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Calculate and create predictions';}
});
$('#ideaForm').addEventListener('submit',async event=>{
  event.preventDefault();const button=$('#generateButton');const resident_id=$('#ideaResident').value,text=$('#ideaText').value.trim();
  if(!resident_id){openResidentForm();return;}button.disabled=true;button.textContent='Developing hypotheses…';
  try{const result=await post('/api/ideas',{resident_id,text});await refresh();$('#ideaText').value='';toast(`${result.designs.length} new prediction-first experiment${result.designs.length===1?'':'s'} added · ${result.idea.engine}`);}
  catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Generate experiments →';}
});
$('#treeSearchButton').addEventListener('click',async()=>{
  const resident_id=$('#ideaResident').value,idea=$('#ideaText').value.trim();if(!resident_id||idea.length<3){toast('Select a resident and enter an idea before running tree search.');return;}
  const button=$('#treeSearchButton');button.disabled=true;button.textContent='Searching draft / improve / debug branches…';
  try{const result=await post('/api/automind/search',{resident_id,idea,steps:3});toast(`AutoMind search completed: ${result.nodes} nodes, ${result.valid_solutions} valid solutions.`);}
  catch(error){toast(error.message);}finally{button.disabled=false;button.textContent='Run adaptive tree search';}
});
let mobileLayout=window.innerWidth<768;
window.addEventListener('resize',()=>{const next=window.innerWidth<768;if(next!==mobileLayout){mobileLayout=next;renderNetwork();}});
$('#dailyLogDate').value=localDateValue();
refresh().catch(error=>{$('#engineStatus').textContent='Backend unavailable';toast(`Could not connect to the AutoMind Resonance backend: ${error.message}`);});
