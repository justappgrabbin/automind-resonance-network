// Friend Space: local resident identity, invitations and persisted direct messages.
const root = document.querySelector('#friendSpace');
if (root) {
  const q = id => root.querySelector('#' + id);
  const actor = q('fsActor'), peer = q('fsPeer'), invite = q('fsInvite');
  const history = q('fsHistory'), status = q('fsStatus'), form = q('fsMessageForm');
  const field = q('fsMessage'), requests = q('fsRequests');
  const route = (id, suffix='') => '/api/friend-space/' + encodeURIComponent(id) + suffix;
  let current = null, generation = 0, busy = false, reading = false;
  async function call(path, payload) {
    const options = {cache:'no-store', headers:{'X-Friend-Space':'local'}};
    if (payload !== undefined) {
      options.method = 'POST';
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(payload);
    }
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed (' + response.status + ')');
    return data;
  }
  function optionList(select, rows, placeholder) {
    const before = select.value;
    select.replaceChildren(new Option(placeholder,''));
    for (const row of rows) select.add(new Option(row.name,row.id));
    if (rows.some(row => row.id === before)) select.value = before;
  }
  function line(parent, content) {
    const p = document.createElement('p');
    p.textContent = content;
    parent.append(p);
    return p;
  }
  function label(id) {
    return current?.residents.find(row=>row.id===id)?.name || id;
  }
  function button(parent, title, fn) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'text-action';
    b.textContent = title;
    b.addEventListener('click',fn);
    parent.append(b);
    return b;
  }
  function clearConversation() {
    field.value = '';
    history.replaceChildren();
    form.hidden = true;
    invite.disabled = true;
  }
  function showOverview() {
    const selected = peer.value;
    optionList(peer,current.residents,'Choose a resident');
    if (selected && current.residents.some(r=>r.id===selected)) peer.value=selected;
    requests.replaceChildren();
    for (const row of current.invitations) {
      const incoming = row.recipient === actor.value;
      const other = incoming ? row.sender : row.recipient;
      const item = document.createElement('div');
      line(item,(incoming?'From ':'To ')+label(other)+' · '+row.status);
      if (incoming && row.status==='pending') {
        for (const [title,decision] of [['Accept','accepted'],['Decline','declined']]) {
          const owner = actor.value;
          button(item,title,()=>mutate(()=>call(route(owner,'/invitations/'+encodeURIComponent(row.id)),{decision})));
        }
      }
      requests.append(item);
    }
    if (!current.invitations.length) line(requests,'No invitations yet.');
  }
  async function refresh() {
    if (reading || busy || !root.open) return;
    reading = true;
    const ticket = ++generation;
    try {
      const data = await call('/api/residents');
      if (ticket!==generation) return;
      optionList(actor,data.residents,'Choose your local resident');
      if (!actor.value) {
        current=null;
        optionList(peer,[],'Choose a resident');
        requests.replaceChildren();
        clearConversation();
        status.textContent='Choose a resident to see invitations.';
        return;
      }
      const owner=actor.value;
      const overview = await call(route(owner));
      if (ticket!==generation || owner!==actor.value) return;
      current=overview;
      showOverview();
      const other=peer.value;
      const accepted=current.friends.includes(other);
      const exists=current.invitations.some(r=>
        ['pending','accepted'].includes(r.status) &&
        (r.sender===other || r.recipient===other));
      invite.disabled=!other || exists;
      form.hidden=!accepted;
      if (accepted) {
        const result=await call(route(owner,'/messages/'+encodeURIComponent(other)));
        if (ticket!==generation || owner!==actor.value || other!==peer.value) return;
        const nearBottom=history.scrollHeight-history.scrollTop-history.clientHeight<40;
        const fragment=document.createDocumentFragment();
        for(const msg of result.messages){
          const p=line(fragment,(msg.sender===owner?'You':label(msg.sender))+' · '+new Date(msg.created_at).toLocaleString());
          const body=document.createElement('span');
          body.className='fs-message-body';
          body.textContent=msg.message;
          p.append(body);
        }
        if(!result.messages.length) line(fragment,'No messages yet.');
        history.replaceChildren(fragment);
        if(nearBottom) history.scrollTop=history.scrollHeight;
        status.textContent='Connected locally. Showing up to 200 latest messages.';
      } else {
        history.replaceChildren();
        status.textContent=other ? (exists?'Waiting for invitation acceptance.':'Send an invitation to start messaging.') : 'Choose a resident.';
      }
    } catch(error) {
      if(ticket===generation) {
        current=null; clearConversation();
        status.textContent=error.message;
      }
    } finally {
      reading=false;
      if(ticket!==generation && root.open && !busy) void refresh();
    }
  }
  async function mutate(action) {
    if(busy) return;
    busy=true;
    generation++;
    try {
      await action();
      status.textContent='Saved.';
    } catch(error) {
      status.textContent=error.message;
      window.alert(error.message);
    } finally {
      busy=false;
      void refresh();
    }
  }
  root.addEventListener('toggle',()=>{if(root.open) void refresh();else generation++;});
  actor.addEventListener('change',()=>{
    generation++;current=null;requests.replaceChildren();optionList(peer,[],'Choose a resident');
    clearConversation();void refresh();
  });
  peer.addEventListener('change',()=>{generation++;clearConversation();void refresh();});
  q('fsRefresh').addEventListener('click',()=>void refresh());
  invite.addEventListener('click',()=>{
    const owner=actor.value, other=peer.value;
    if(owner && other) void mutate(()=>call(route(owner,'/invitations'),{peer_id:other}));
  });
  form.addEventListener('submit',event=>{
    event.preventDefault();
    const owner=actor.value,other=peer.value,message=field.value.trim();
    if(!owner || !other || !message) return;
    void mutate(async()=>{
      await call(route(owner,'/messages'),{peer_id:other,message});
      if(actor.value===owner && peer.value===other && field.value.trim()===message) field.value='';
    });
  });
  setInterval(()=>{if(root.open && !root.closest('[hidden]') && !document.hidden) void refresh();},3000);
}
