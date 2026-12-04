const NS='http://www.w3.org/2000/svg';
function el(tag, cls, texte){const e=document.createElement(tag); if(cls) e.className=cls; if(texte!==undefined&&texte!==null) e.textContent=texte; return e;}
function sv(tag, a){const e=document.createElementNS(NS, tag); for(const k in (a||{})) e.setAttribute(k, a[k]); return e;}
function bouton(texte, cls, f){const b=el('button', cls, texte); b.type='button'; b.onclick=f; return b;}
let ENTETES={};   // espace du proche : {'X-Code-Proche': code}, ajouté à chaque appel
async function appel(url, opts){opts={...(opts||{})}; opts.headers={...(opts.headers||{}), ...ENTETES};
  const r=await fetch(url, opts); let j=null; try{j=await r.json();}catch(e){} return [r.ok, j, r.status];}
function corpsJson(methode, objet){return {method:methode, headers:{'Content-Type':'application/json'}, body:JSON.stringify(objet)};}
function dateFr(iso, opts){const t=new Date(iso+'T12:00:00').toLocaleDateString('fr-FR', opts); return t.charAt(0).toUpperCase()+t.slice(1);}
function virgule(x){return (Math.round(x*100)/100).toFixed(2).replace('.', ',');}
function icone(nom){
  const s=sv('svg',{viewBox:'0 0 24 24','aria-hidden':'true',fill:'none',stroke:'currentColor','stroke-width':'2','stroke-linecap':'round','stroke-linejoin':'round'});
  const d={
    mesure:[['path',{d:'M12 2.8C8.7 7.2 6.2 10.5 6.2 14a5.8 5.8 0 0 0 11.6 0c0-3.5-2.5-6.8-5.8-11.2z',fill:'currentColor',stroke:'none'}]],
    prise:[['g',{transform:'rotate(-45 12 12)'},[['rect',{x:'3.5',y:'8.3',width:'17',height:'7.4',rx:'3.7'}],['path',{d:'M7.2 8.3h4.8v7.4H7.2a3.7 3.7 0 0 1 0-7.4z',fill:'currentColor',stroke:'none'}]]]],
    controle:[['rect',{x:'3.5',y:'5',width:'17',height:'15.5',rx:'3.5'}],['path',{d:'M3.5 10h17M8 3v4M16 3v4'}]],
    info:[['path',{d:'M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2H4.5z'}],['path',{d:'M10 20.5a2 2 0 0 0 4 0'}]],
    fait:[['path',{d:'M5 12.5l4.3 4.3L19 7.3','stroke-width':'2.6'}]],
    coeur:[['path',{d:'M12 20s-7.5-4.4-7.5-10A4.3 4.3 0 0 1 12 7.5 4.3 4.3 0 0 1 19.5 10c0 5.6-7.5 10-7.5 10z',fill:'currentColor',stroke:'none'}]],
    jour:[['circle',{cx:'12',cy:'12',r:'4.2'}],['path',{d:'M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M5.5 18.5l1.7-1.7M16.8 7.2l1.7-1.7'}]],
    carnet:[['rect',{x:'5',y:'3.5',width:'14',height:'17',rx:'2.5'}],['path',{d:'M9 8h6M9 12h6M9 16h3'}]],
    plan:[['rect',{x:'4',y:'5',width:'16',height:'15',rx:'3'}],['path',{d:'M8 3.5v3M16 3.5v3M8 12h3M8 16h6'}]],
    proches:[['circle',{cx:'9',cy:'8.5',r:'3.2'}],['circle',{cx:'17',cy:'10',r:'2.4'}],['path',{d:'M3.5 19.5a5.5 5.5 0 0 1 11 0M14.5 19.5a3.8 3.8 0 0 1 6.5-2.7'}]],
    micro:[['rect',{x:'9',y:'3',width:'6',height:'11',rx:'3'}],['path',{d:'M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7'}]],
    bulle:[['path',{d:'M4.5 6.5a3 3 0 0 1 3-3h9a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3H11l-4.5 4v-4h0a2 2 0 0 1-2-2z'}],['path',{d:'M10 8.6a2 2 0 1 1 2.6 1.9c-.5.2-.6.5-.6 1M12 13.6v.1','stroke-width':'2.2'}]],
    appareil:[['path',{d:'M4 8.5a2 2 0 0 1 2-2h2l1.5-2h5l1.5 2h2a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z'}],['circle',{cx:'12',cy:'13',r:'3.5'}]],
    telecharger:[['path',{d:'M12 4v11M7 10.5l5 5 5-5M5 19.5h14'}]],
    cal:[['rect',{x:'3.5',y:'5',width:'17',height:'15.5',rx:'3.5','stroke-width':'2.4'}],['path',{d:'M3.5 10h17','stroke-width':'2.4'}]],
  }[nom]||[];
  const ajoute=(parent, liste)=>{for(const [t,a,enf] of liste){const e=sv(t,a); if(enf) ajoute(e, enf); parent.append(e);}};
  ajoute(s, d);
  if(nom==='cal') s.setAttribute('class','cal');
  return s;
}
// L'anneau « ma journée » : un segment par prise ou mesure prévue.
function anneau(items, grand, petit, bas){
  const c=140, r=110, w=24, s=sv('svg',{viewBox:'0 0 280 280',class:'anneau',role:'img'});
  s.setAttribute('aria-label', grand+' '+petit+'. '+(bas||''));
  const n=items.length, ecart=(n>1? Math.min(16, 360/n*0.45):0);
  const pt=(deg)=>{const a=(deg-90)*Math.PI/180; return [c+r*Math.cos(a), c+r*Math.sin(a)];};
  if(!n) s.append(sv('circle',{cx:c,cy:c,r:r,fill:'none',stroke:'var(--ciel)','stroke-width':w}));
  items.forEach((it,i)=>{
    const coul = it.fait ? 'var(--bleu)' : (it.en_retard ? 'var(--ambre-vif)' : 'var(--ciel)');
    if(n===1){ s.append(sv('circle',{cx:c,cy:c,r:r,fill:'none',stroke:coul,'stroke-width':w})); return; }
    const a0=i*360/n+ecart/2, a1=(i+1)*360/n-ecart/2, [x0,y0]=pt(a0), [x1,y1]=pt(a1);
    s.append(sv('path',{d:`M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 ${a1-a0>180?1:0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`,
                        fill:'none',stroke:coul,'stroke-width':w,'stroke-linecap':'round'}));
  });
  const t=(cls, y, txt)=>{const e=sv('text',{x:c,y:y,'text-anchor':'middle',class:cls}); e.textContent=txt; s.append(e);};
  t('grand', 150, grand); t('petit', 180, petit); if(bas) t('bas', 208, bas);
  return s;
}
// --- Application installable et notifications ---
let invitationInstall=null;
window.addEventListener('beforeinstallprompt', e=>{ e.preventDefault(); invitationInstall=e; });
if('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(()=>{});
function b64(cle){ const p='='.repeat((4-cle.length%4)%4), s=atob((cle+p).replace(/-/g,'+').replace(/_/g,'/')); return Uint8Array.from([...s].map(c=>c.charCodeAt(0))); }
async function etatNotifications(){
  if(!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) return 'impossible';
  if(Notification.permission==='denied') return 'refuse';
  const reg=await navigator.serviceWorker.ready; const ab=await reg.pushManager.getSubscription();
  return ab && Notification.permission==='granted' ? 'actif' : 'a_activer';
}
async function activerNotifications(url, extra){
  const perm=await Notification.requestPermission(); if(perm!=='granted') return false;
  const [, c]=await appel('/push/cle'); const reg=await navigator.serviceWorker.ready;
  const ab=await reg.pushManager.subscribe({userVisibleOnly:true, applicationServerKey:b64(c.cle)});
  const [ok]=await appel(url, corpsJson('POST', {...extra, abonnement:ab.toJSON()})); return ok;
}
function carteInstallation(texteNotif, url, extra){
  const z=el('div'); z.style.margin='14px 20px 0';
  etatNotifications().then(etat=>{
    if(etat==='a_activer'){ const a=el('div','avis'); a.append(el('p','',texteNotif));
      const b=bouton('Activer les notifications','b b-plein',async()=>{ b.disabled=true; const ok=await activerNotifications(url, extra);
        a.replaceChildren(el('p','', ok?'Notifications activées sur ce téléphone.':"Les notifications n'ont pas pu être activées.")); });
      a.append(b); z.append(a); }
    if(etat==='refuse'){ const a=el('div','avis'); a.append(el('p','',"Les notifications sont bloquées pour Shifa AI. Pour les recevoir, autorisez-les dans les réglages du site, dans Chrome.")); z.append(a); }
    if(invitationInstall){ const a=el('div','avis'); a.append(el('p','','Installez Shifa AI sur ce téléphone : il s\'ouvrira comme une application, avec son icône.'));
      a.append(bouton('Installer','b b-plein',async()=>{ invitationInstall.prompt(); await invitationInstall.userChoice; invitationInstall=null; a.remove(); })); z.append(a); }
  });
  return z;
}
function actionnables(rappels){return rappels.filter(r=>r.type==='prise'||r.type==='mesure');}
function carteRappel(r, actions){
  const ligne=el('div','ligne'), rail=el('div','rail');
  rail.append(el('span','h',r.heure), el('span','t'));
  const c=el('div','carte t-'+r.type+(r.fait?' fait':'')+(r.en_retard&&!r.fait?' retard':''));
  const p=el('span','pastille'); p.append(icone(r.fait?'fait':r.type)); c.append(p);
  const corps=el('div'); corps.append(el('div','nom',r.titre));
  if(r.fait) corps.append(el('div','etat', r.type==='prise'?'Pris':'Fait'));
  else { corps.append(el('div','txt',r.texte)); if(r.en_retard) corps.append(el('div','etat r','Pas encore confirmé')); }
  if(actions && actions.childElementCount) corps.append(actions);
  c.append(corps); ligne.append(rail, c); return ligne;
}
