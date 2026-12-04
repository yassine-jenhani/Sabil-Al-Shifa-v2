const PID = Number(document.body.dataset.pid);   // posé par le gabarit, jamais lu dans l'URL
const ONGLETS=[['jour','Aujourd\'hui','jour'],['carnet','Carnet','carnet'],['plan','Mon plan','plan'],['proches','Proches','proches']];
let vueActive='jour', jourSel=null, aujourdhui=null;
const API={qui:'patient', lirePhoto:'/lire-photo/'+PID, mesures:'/mesures/'+PID, corpsMesure:c=>c,
  feuille:'/papier/feuille/'+PID, feuilleEnregistrer:'/papier/feuille/'+PID+'/enregistrer', ordonnance:'/papier/ordonnance/'+PID,
  plan:'/plan/'+PID, preControle:'/pre-controle/'+PID};
const APRES={mesure:()=>vueJour(), carnet:['Voir mon carnet',()=>vueCarnet()], plan:['Voir mon plan',()=>vuePlan()]};

function dessinerOnglets(){
  const z=document.getElementById('onglets'); z.replaceChildren();
  for(const [code,lib,ic] of ONGLETS){
    const b=bouton('', 'onglet', ()=>{vueActive=code; dessinerOnglets(); afficher();});
    b.append(icone(ic), el('span','',lib)); if(code===vueActive) b.setAttribute('aria-current','page'); z.append(b);
  }
}
function afficher(){ ({jour:vueJour, carnet:vueCarnet, plan:vuePlan, proches:vueProches})[vueActive](); window.scrollTo(0,0); }
function ajouterJours(iso, n){const d=new Date(iso+'T12:00:00'); d.setDate(d.getDate()+n); return d.toISOString().slice(0,10);}

async function vueJour(){
  const v=document.getElementById('vue');
  const [ok, d] = await appel('/aujourdhui/'+PID+(jourSel?('?jour='+jourSel):''));
  if(!ok){ v.replaceChildren(el('p','vide','Ce patient est introuvable.')); return; }
  aujourdhui=d.aujourdhui; jourSel=d.jour;
  const estAuj = d.jour===d.aujourdhui;
  const haut=el('header','haut');
  const prenom=(d.prenom||'').replace(/\s*\((fictif|fictive)\)\s*/,'');
  const ligneHaut=el('div'); ligneHaut.style.cssText='display:flex;justify-content:space-between;align-items:flex-start;gap:10px';
  ligneHaut.append(el('h1','salut','Bonjour'+(prenom?', '+prenom:'')));
  if(!(window.matchMedia('(display-mode: standalone)').matches || navigator.standalone)){
    const bi=bouton('', 'b b-doux', installer); bi.style.cssText='min-height:44px;padding:4px 14px;font-size:16px;display:flex;gap:6px;align-items:center;flex:none';
    const ic=icone('telecharger'); ic.style.cssText='width:20px;height:20px'; bi.append(ic, el('span','','Installer')); ligneHaut.append(bi);
  }
  haut.append(ligneHaut, el('p','date', dateFr(d.jour,{weekday:'long',day:'numeric',month:'long'})));
  const sem=el('div','semaine'); haut.append(sem);
  const centre=el('section','centre');
  const items=actionnables(d.rappels), faits=items.filter(r=>r.fait).length;
  const maintenant=new Date().toTimeString().slice(0,5);
  const prochain=items.find(r=>!r.fait && r.heure>=maintenant), restants=items.filter(r=>!r.fait).length;
  let bas = !items.length ? '' : (faits===items.length ? 'Tout est fait' : (estAuj && prochain ? 'Prochain : '+prochain.heure : (restants+' à confirmer')));
  if(d.controle===d.jour) bas='Jour du contrôle';
  centre.append(anneau(items, items.length? String(faits):'0', items.length? 'sur '+items.length+(estAuj?' aujourd\'hui':' ce jour-là') : 'rien de prévu', bas));
  const leg=el('div','legende');
  for(const [c,t] of [['var(--bleu)','fait'],['var(--ambre-vif)','en retard'],['var(--ciel)','à venir']]){const s=el('span'); const i=el('i'); i.style.background=c; s.append(i, t); leg.append(s);}
  centre.append(leg);
  const mal=bouton('', 'mal', ()=>mesurer('autre', null, ['tremblements_sueurs']));
  mal.append(icone('coeur'), el('span','','Je ne me sens pas bien'));
  const perso=d.personnalisation||{affichage:'standard', conseils:[]};
  document.body.className=perso.affichage;
  const duo=el('div','duo');
  const bp=bouton('', 'b-carte', parler); bp.append(icone('micro'), el('span','', perso.parler_en_premier?'Parler à Shifa AI':'Parler'));
  const bq=bouton('', 'b-carte', demander); bq.append(icone('bulle'), el('span','','Poser une question'));
  duo.append(bp, bq);
  const zone=[haut, centre, mal, duo];
  if(d.encouragement){
    const b=el('div','bulle'); b.append(el('div','',d.encouragement.fr));
    const tn=el('div','tn',d.encouragement.tn); tn.dir='rtl'; tn.lang='ar'; b.append(tn); zone.push(b);
  }
  zone.push(carteInstallation('Recevez vos rappels à l\'heure, même quand l\'application est fermée.', '/push/abonner/'+PID, {}));
  for(const c of perso.conseils){
    const a=el('div','avis'); a.style.margin='14px 20px 0'; a.append(el('p','',c.texte));
    if(c.code==='ajouter_proche') a.append(bouton('Ajouter un proche','b b-plein',()=>{vueActive='proches'; dessinerOnglets(); afficher();}));
    zone.push(a);
  }
  if(d.questions_avant_controle && !Object.keys(d.reponses_deja||{}).length) zone.push(...await blocQuestions());
  zone.push(el('h2','titre', estAuj?'Ma journée':'Ce jour-là'));
  if(!d.rappels.length) zone.push(el('p','vide','Aucun rappel ce jour-là. Votre plan se remplit dans l\'onglet « Mon plan ».'));
  for(const r of d.rappels){
    const a=el('div','actions');
    if(r.type==='prise' && !r.fait && d.jour<=d.aujourdhui){
      a.append(bouton('C\'est pris','b b-plein',()=>prise(r.cle,'pris')), bouton('Pas encore','b b-doux',()=>prise(r.cle,'pas_encore')));
    } else if(r.type==='mesure' && !r.fait && estAuj){
      const [m, rep] = {a_jeun:['a_jeun',null], avant_dejeuner:['avant_repas','dejeuner'], apres_dejeuner:['apres_repas','dejeuner'],
                        avant_diner:['avant_repas','diner'], apres_diner:['apres_repas','diner']}[r.colonne];
      a.append(bouton('Photographier mon lecteur','b b-plein',()=>mesurer(m, rep, [])));
    }
    zone.push(carteRappel(r, a));
  }
  zone.push(el('p','note',d.ramadan), el('p','note',d.avertissement));
  v.replaceChildren(...zone);
  semaine(sem, d);
}
async function semaine(sem, d){
  const lundi=ajouterJours(d.jour, -((new Date(d.jour+'T12:00:00').getDay()+6)%7));
  const jours=[...Array(7)].map((_,k)=>ajouterJours(lundi,k));
  const infos=await Promise.all(jours.map(j=>appel('/aujourdhui/'+PID+'?jour='+j).then(([ok,x])=>ok?x:null)));
  jours.forEach((j,k)=>{
    const b=bouton('', 'jour'+(j===d.aujourdhui?' auj':'')+(j===d.jour?' sel':''), ()=>{jourSel=j; vueJour();});
    b.setAttribute('aria-label', dateFr(j,{weekday:'long',day:'numeric',month:'long'}));
    b.append(el('span','l','LMMJVSD'[k]), el('span','n', String(Number(j.slice(8)))));
    const x=infos[k], it=x?actionnables(x.rappels):[];
    if(x && x.controle===j) b.append(icone('cal'));
    else if(!it.length) b.append(el('span','point'));
    else if(j>d.aujourdhui) b.append(el('span','point p-avenir'));
    else { const f=it.filter(r=>r.fait).length; b.append(el('span','point '+(f===it.length?'p-complet':'p-partiel'))); }
    sem.append(b);
  });
}
async function installer(){
  if(invitationInstall){ invitationInstall.prompt(); await invitationInstall.userChoice; invitationInstall=null; return; }
  const ios=/iphone|ipad|ipod/i.test(navigator.userAgent);
  feuille(el('h3','','Installer Shifa AI'), el('p','', ios ? "Dans Safari, touchez le bouton Partager, puis « Sur l'écran d'accueil »."
      : "Dans Chrome, ouvrez le menu ⋮ en haut à droite, puis « Installer l'application » ou « Ajouter à l'écran d'accueil »."),
      el('p','txt','Shifa AI s\'ouvrira ensuite comme une application, avec son icône.'), bouton('Compris','b b-plein b-large',fermer));
}
async function prise(cle, statut){ await appel('/prises/'+PID, corpsJson('POST',{cle,statut})); vueJour(); }

// --- Carnet ---
const NOMS={a_jeun:'À jeun', avant_repas:'Avant repas', apres_repas:'Après repas', coucher:'Coucher', nuit:'Nuit', autre:'Autre'};
async function vueCarnet(){
  const v=document.getElementById('vue');
  const [, c] = await appel('/controle/'+PID); const [, k] = await appel('/carnet/'+PID+'?jours=14');
  const zone=[el('header','haut')]; zone[0].append(el('h1','salut','Mon carnet'), el('p','date','Vos mesures, telles que votre médecin les verra.'));
  const sp=el('div','section'); const bf=bouton('', 'b-papier', ()=>photographierPapier('feuille'));
  bf.append(icone('appareil'), el('span','','Photographier la feuille du médecin')); sp.append(bf); zone.push(sp);
  if(c && c.tableau){
    const t=c.tableau, p=el('div','panneau');
    p.append(el('h3','','Pour le contrôle du '+dateFr(c.controle,{day:'numeric',month:'long'})), el('div','txt',t.remplies+' mesures sur '+t.attendues));
    const g=el('table','grille'), tr=el('tr'); tr.append(el('th',''));
    const court={a_jeun:'À jeun',avant_dejeuner:'Av. déj.',apres_dejeuner:'Ap. déj.',avant_diner:'Av. dîner',apres_diner:'Ap. dîner'};
    for(const [col] of t.colonnes) tr.append(el('th','',court[col])); g.append(tr);
    for(const j of t.jours){
      const r=el('tr'); r.append(el('th','',dateFr(j.date,{day:'numeric',month:'numeric'})));
      for(const [col] of t.colonnes){ const x=j.cases[col]; r.append(x? el('td', x.bas?'bas':'', virgule(x.g_l)) : el('td','manque','·')); }
      g.append(r);
    }
    p.append(g); zone.push(el('div','section'), ); zone[zone.length-1].append(p);
  }
  if(c && c.malaises && c.malaises.length){
    const pm=el('div','panneau'); pm.append(el('h3','','Quand vous ne vous sentiez pas bien'));
    for(const m of c.malaises.slice().reverse()){
      const l=el('div','jourcarnet'); l.append(el('span','d',m.date.slice(0,5)));
      const vs=el('div','valeurs'); vs.append(el('span', m.raisons.includes('valeur basse')?'bas':'', virgule(m.g_l)+' g/L à '+m.date.slice(6)));
      l.append(vs); pm.append(l);
    }
    const sm=el('div','section'); sm.append(pm); zone.push(sm);
  }
  if(c && c.tableau){ zone.push(el('p','note','En rouge : sous 0,70 g/L. Les valeurs sont en g/L.')); v.replaceChildren(...zone); return; }
  const p2=el('div','panneau'); p2.append(el('h3','','Les 14 derniers jours'));
  const jours=Object.entries(k||{}).reverse();
  if(!jours.length) p2.append(el('div','txt','Pas encore de mesure. Votre première photo du lecteur apparaîtra ici.'));
  for(const [jour, vals] of jours){
    const l=el('div','jourcarnet'); l.append(el('span','d',jour)); const vs=el('div','valeurs');
    for(const [m,x] of Object.entries(vals)){ vs.append(el('span', x<0.70?'bas':'', NOMS[m]+' '+virgule(x))); }
    l.append(vs); p2.append(l);
  }
  const s2=el('div','section'); s2.append(p2); zone.push(s2);
  zone.push(el('p','note','En rouge : sous 0,70 g/L. Les valeurs sont en g/L.'));
  v.replaceChildren(...zone);
}

// --- Mon plan ---
async function vuePlan(){
  const v=document.getElementById('vue');
  const [ok, p] = await appel('/plan/'+PID);
  const haut=el('header','haut'); haut.append(el('h1','salut','Mon plan'), el('p','date','Ce que votre médecin a prescrit.'));
  const s=el('div','section');
  const bo=bouton('', 'b-papier', ()=>photographierPapier('ordonnance'));
  bo.append(icone('appareil'), el('span','','Photographier mon ordonnance')); s.append(bo);
  if(!ok){ s.append(el('div','panneau','Votre plan n\'est pas encore saisi. Remplissez-le avec votre médecin, votre pharmacien ou un proche, à partir de l\'ordonnance.'), await panneauProfil()); v.replaceChildren(haut, s); return; }
  for(const x of p.prises){
    const c=el('div','panneau'); c.append(el('h3','',x.medicament)); const h=el('div','heures');
    for(const t of x.heures) h.append(el('span','',t)); c.append(h);
    if(x.consigne) c.append(el('div','txt','Ordonnance : '+x.consigne+(x.verifie_par_medecin?' (vérifié par le médecin)':' (recopié, non vérifié par le médecin)')));
    s.append(c);
  }
  const prochains=p.controles.filter(d=>d>=(aujourdhui||'')); const c2=el('div','panneau');
  c2.append(el('h3','','Prochain contrôle'), el('div','', prochains.length? dateFr(prochains[0],{weekday:'long',day:'numeric',month:'long'}) : 'Pas de date notée'));
  c2.append(el('div','txt','Les '+p.jours_cycle+' jours avant, Shifa AI vous rappelle 5 mesures par jour.'));
  s.append(c2);
  const c3=el('div','panneau'); c3.append(el('h3','','Ramadan'), el('div','',p.ramadan_texte)); s.append(c3);
  s.append(await panneauProfil());
  v.replaceChildren(haut, s, el('p','note',p.avertissement));
}

// --- Mon profil : Shifa AI s'adapte à l'âge et à la situation, sans changer les règles médicales ---
async function panneauProfil(){
  const [, pr]=await appel('/profil/'+PID); const c=el('div','panneau'); if(!pr) return c;
  const etat={annee_naissance:pr.annee_naissance, vit_seul:pr.vit_seul, affichage:pr.affichage};
  const an=el('input','champ'); an.type='number'; an.inputMode='numeric'; an.placeholder='Ex. : 1956'; an.setAttribute('aria-label','Année de naissance');
  if(pr.annee_naissance) an.value=pr.annee_naissance;
  const seul=bouton('Je vis seul(e)','puce',()=>{etat.vit_seul=!etat.vit_seul; seul.setAttribute('aria-pressed',String(etat.vit_seul));}); seul.setAttribute('aria-pressed',String(!!pr.vit_seul));
  const aff=el('div','choix');
  for(const [v,t] of [['auto','Automatique'],['grand','Grand affichage'],['standard','Standard']]){
    const b=bouton(t,'puce',()=>{etat.affichage=v; for(const x of aff.children) x.setAttribute('aria-pressed','false'); b.setAttribute('aria-pressed','true');});
    b.setAttribute('aria-pressed', String(pr.affichage===v)); aff.append(b); }
  const ok=el('div','txt','');
  c.append(el('h3','','Mon profil'), el('div','txt','Année de naissance'), an, el('div','choix'), el('div','txt','Affichage (automatique : grand à partir de 65 ans)'), aff,
           bouton('Enregistrer mon profil','b b-plein b-large',async()=>{
             const a=parseInt(an.value,10); const corps={vit_seul:etat.vit_seul, affichage:etat.affichage}; if(a) corps.annee_naissance=a;
             const [r]=await appel('/profil/'+PID, corpsJson('PUT',corps)); ok.textContent=r?'Profil enregistré.':'Vérifiez l\'année de naissance.';
           }), ok, bouton('Se déconnecter','b b-doux b-large',async()=>{ await appel('/api/deconnexion',{method:'POST'}); location.href='/'; }));
  c.lastChild.style.marginTop='10px';
  c.children[3].append(seul);
  return c;
}

// --- Mes proches ---
async function vueProches(){
  const v=document.getElementById('vue');
  const [, liste] = await appel('/aidants/'+PID);
  const haut=el('header','haut'); haut.append(el('h1','salut','Mes proches'), el('p','date','Un proche peut être prévenu si une prise n\'est pas confirmée ou si votre sucre est bas.'));
  const s=el('div','section');
  for(const a of (liste||[])){
    const c=el('div','panneau'); c.append(el('h3','',a.nom), el('div','txt', !a.actif?'Accès retiré':(a.role==='medecin'?'Peut lire votre rapport':'Peut voir vos rappels et vos alertes')));
    if(a.actif) c.append(bouton('Retirer l\'accès','b b-doux',async()=>{await appel('/aidants/'+PID+'/'+a.id+'/revoquer',{method:'POST'}); vueProches();}));
    s.append(c);
  }
  const f=el('div','panneau'); const i=el('input','champ'); i.placeholder='Prénom du proche'; i.setAttribute('aria-label','Prénom du proche');
  f.append(el('h3','','Ajouter un proche'), i, el('div','actions'));
  f.lastChild.append(bouton('Créer son code','b b-plein b-large',async()=>{
    if(!i.value.trim()) return i.focus();
    const [ok, r] = await appel('/aidants/'+PID, corpsJson('POST',{nom:i.value.trim()}));
    if(!ok) return;
    f.replaceChildren(el('h3','','Code pour '+i.value.trim()), el('div','code',r.code), el('div','txt',r.avertissement),
      el('div','txt','Votre proche l\'entre sur la page « Espace aidant ».'), bouton('Terminé','b b-doux b-large',vueProches));
  }));
  s.append(f);
  const m=el('div','panneau'); m.append(el('h3','','Mon médecin'), el('div','txt','Donnez un code à votre médecin : il pourra lire votre rapport pendant 30 jours, sur l\'espace médecin.'));
  for(const a of (liste||[]).filter(x=>x.role==='medecin' && x.actif)) m.append(el('div','txt', a.nom+' : accès jusqu\'au '+dateFr(a.expire.slice(0,10),{day:'numeric',month:'long'})));
  m.append(bouton('Créer un code pour mon médecin','b b-plein b-large',async()=>{
    const [ok, r]=await appel('/medecins/'+PID, corpsJson('POST',{nom:'Mon médecin'})); if(!ok) return;
    m.replaceChildren(el('h3','','Code pour votre médecin'), el('div','code',r.code), el('div','txt',r.avertissement), bouton('Terminé','b b-doux b-large',vueProches)); }));
  s.append(m); v.replaceChildren(haut, s);
}

// --- IA 2 : parler au lieu d'écrire ---
let enreg=null, flux=null, morceaux=[];
function parler(){
  const etat=el('div','txt','Appuyez, parlez en tunisien ou en français, puis appuyez encore.');
  etat.style.textAlign='center';
  const b=bouton('', 'micro', ()=>basculer(b, etat)); b.append(icone('micro')); b.setAttribute('aria-label','Commencer à parler');
  feuille(el('h3','','Dites ce qui se passe'), b, etat);
}
async function basculer(b, etat){
  if(enreg && enreg.state==='recording'){ enreg.stop(); flux.getTracks().forEach(t=>t.stop()); b.classList.remove('rec'); etat.textContent='Je réfléchis…'; return; }
  if(!navigator.mediaDevices || !window.MediaRecorder){ etat.textContent="Le micro n'est pas disponible ici : ouvrez Shifa AI à l'adresse 127.0.0.1 ou en https."; return; }
  try{ flux=await navigator.mediaDevices.getUserMedia({audio:true}); }catch(e){ etat.textContent="Shifa AI n'a pas accès au micro. Autorisez-le dans le navigateur."; return; }
  morceaux=[]; enreg=new MediaRecorder(flux);
  enreg.ondataavailable=e=>{ if(e.data.size) morceaux.push(e.data); }; enreg.onstop=envoyerVoix; enreg.start();
  b.classList.add('rec'); b.setAttribute('aria-label','Arrêter'); etat.textContent='Je vous écoute… Appuyez pour arrêter.';
}
async function envoyerVoix(){
  const type=enreg.mimeType || 'audio/webm', fd=new FormData(); fd.append('audio', new Blob(morceaux,{type}), 'voix.webm');
  const [ok, v]=await appel('/voix/'+PID, {method:'POST', body:fd});
  if(!ok || !v.audible){ feuille(el('h3','', (v&&v.message)||"Je n'ai pas bien entendu."), bouton('Réessayer','b b-plein b-large',parler)); return; }
  const blocs=[el('h3','','Voici ce que j\'ai compris')];
  const tn=el('div','entendu', v.transcription); tn.dir='auto'; blocs.push(tn, el('div','txt','En français : '+v.traduction_fr));
  for(const a of v.alertes){ const x=el('div','alerte forte'); x.append(el('p','',a)); blocs.push(x); }
  const choisis=new Set(v.contexte.map(c=>c.code));
  if(v.contexte.length){
    const ch=el('div','choix');
    for(const c of v.contexte){ const p=bouton(c.libelle,'puce',()=>{ choisis.has(c.code)?choisis.delete(c.code):choisis.add(c.code); p.setAttribute('aria-pressed', String(choisis.has(c.code))); });
      p.setAttribute('aria-pressed','true'); ch.append(p); }
    blocs.push(el('div','txt','Noté avec votre prochaine mesure (touchez pour retirer) :'), ch);
  }
  const a=el('div','actions');
  if(v.question_pour_medecin){
    blocs.push(el('div','txt','Votre question pour le médecin : « '+v.question_pour_medecin+' »'));
    const bq=bouton('Envoyer la question au médecin','b b-doux',async()=>{ await appel('/questions-patient/'+PID, corpsJson('POST',{texte:v.question_pour_medecin, original:v.transcription, origine:'voix'})); bq.textContent='Question envoyée ✓'; bq.disabled=true; });
    a.append(bq);
  }
  a.append(bouton('Mesurer maintenant','b b-plein',()=>{ const c=[...choisis]; fermer(); mesurer('autre', null, c); }), bouton('Terminé','b b-doux',fermer));
  blocs.push(a); feuille(...blocs);
}

// --- IA 3 : une question, une fiche relue ---
function demander(){
  const t=el('textarea','champ'); t.placeholder='Ex. : je peux jeûner pendant le Ramadan ?'; t.setAttribute('aria-label','Votre question');
  feuille(el('h3','','Votre question'), t, el('div','txt','Shifa AI répond seulement avec des fiches relues par un médecin. Il ne donne jamais de dose.'),
    bouton('Demander','b b-plein b-large', async()=>{
      const q=t.value.trim(); if(q.length<2) return t.focus();
      const [, r]=await appel('/fiches/question/'+PID, corpsJson('POST',{texte:q}));
      const blocs=[el('h3','', (r&&r.titre)||'Réponse')], c=el('div', r&&r.fiche?'fiche':'alerte'); c.append(el('p','', r?r.texte:'Réessayez.')); blocs.push(c);
      if(r && r.valide_par) blocs.push(el('div','txt','Fiche relue par : '+r.valide_par));
      if(r && r.methode==='mots_cles') blocs.push(el('div','txt',"Fiche choisie par mots-clés : l'IA n'a pas répondu."));
      if(r && r.proposer_ajout){ const b=bouton('Ajouter ma question au rapport du médecin','b b-plein b-large', async()=>{ await appel('/questions-patient/'+PID, corpsJson('POST',{texte:q, origine:'ecrit'})); b.textContent='Ajoutée au rapport ✓'; b.disabled=true; }); blocs.push(b); }
      const f=bouton('Fermer','b b-doux b-large',fermer); f.style.marginTop='8px'; blocs.push(f); feuille(...blocs);
    }));
  t.focus();
}

dessinerOnglets(); afficher();
setInterval(()=>{ if(vueActive==='jour' && document.getElementById('voile').hidden && !document.hidden) vueJour(); }, 120000);
