// Le proche suit la journée du patient et, si le patient n'a pas de smartphone, saisit à sa place.
// Tout ce qu'il saisit part avec son code (en-tête X-Code-Proche) et apparaît « saisi par le proche » dans le rapport.
let code='', PRENOM='';
const API={qui:'proche', lirePhoto:'/proche/lire-photo', mesures:'/proche/mesures', corpsMesure:c=>c,
  feuille:'/proche/papier/feuille', feuilleEnregistrer:'/proche/papier/feuille/enregistrer', ordonnance:'/proche/papier/ordonnance',
  plan:'/proche/plan', preControle:'/proche/pre-controle'};
const APRES={mesure:()=>voir(), carnet:['Revenir à sa journée',()=>voir()], plan:['Revenir à sa journée',()=>voir()]};
const CLE='shifa_code_proche';
function lireCode(){ try{ const c=sessionStorage.getItem(CLE); if(c){ sessionStorage.removeItem(CLE); return [c, true]; } }catch(e){}
  try{ return [localStorage.getItem(CLE)||'', false]; }catch(e){ return ['', false]; } }
function retenir(c){ try{ localStorage.setItem(CLE, c); }catch(e){} }
function oublier(){ try{ localStorage.removeItem(CLE); }catch(e){} code=''; ENTETES={}; accueil(); }

function accueil(message, nouveau){
  const haut=el('header','haut proche'); haut.append(el('h1','salut','Espace proche'), el('p','date','Suivez la journée de votre proche et, sans smartphone, saisissez à sa place.'));
  const p=el('div','panneau'); const i=el('input','champ'); i.autocomplete='off'; i.setAttribute('aria-label','Code'); i.placeholder='Code à 10 caractères';
  p.append(el('h3','','Le code de votre proche'), i);
  const lab=el('label','case'); const cb=el('input'); cb.type='checkbox'; cb.checked=true; lab.append(cb, el('span','','Se souvenir de ce code sur ce téléphone'));
  p.append(lab);
  if(message) p.append(el('div','alerte',message));
  const a=el('div','actions'); a.append(bouton('Ouvrir son espace','b b-plein b-large',()=>{code=i.value.trim(); if(cb.checked) retenir(code); voir();})); p.append(a);
  const s=el('div','section'); s.append(p);
  s.append(el('p','note-haut','Pas encore de code ? Le patient le crée dans son application, onglet « Proches ». Sans smartphone, créez son compte ensemble, sur votre téléphone : vous recevrez le code à la fin.'));
  const lien=el('a','lien-proche','Créer le compte de mon proche'); lien.href='/inscription-proche'; s.append(lien);
  document.getElementById('vue').replaceChildren(haut, s);
}

function choisirMoment(colonne){
  const MOMENTS=[['a_jeun','À jeun','a_jeun',null],['avant_dejeuner','Avant le déjeuner','avant_repas','dejeuner'],['apres_dejeuner','2 h après le déjeuner','apres_repas','dejeuner'],
                 ['avant_diner','Avant le dîner','avant_repas','diner'],['apres_diner','2 h après le dîner','apres_repas','diner'],['autre','Autre moment','autre',null]];
  let choix=MOMENTS.find(x=>x[0]===colonne)||null, mal=false;
  const go=bouton('Photographier son lecteur','b b-plein b-large',()=>{ if(!choix) return; const ctx=mal?['tremblements_sueurs']:[]; fermer(); mesurer(choix[2], choix[3], ctx); });
  go.disabled=!choix;
  const ch=el('div','puces-moment');
  for(const x of MOMENTS){ const b=bouton(x[1],'puce',()=>{ choix=x; for(const bb of ch.children) bb.setAttribute('aria-pressed','false'); b.setAttribute('aria-pressed','true'); go.disabled=false; });
    b.setAttribute('aria-pressed', String(choix===x)); ch.append(b); }
  const bm=bouton(PRENOM+' ne se sentait pas bien','puce puce-mal',()=>{ mal=!mal; bm.setAttribute('aria-pressed', String(mal)); }); bm.setAttribute('aria-pressed','false');
  feuille(el('h3','','Quelle mesure ?'), el('div','txt centre-txt','Choisissez le moment, puis photographiez l\'écran du lecteur.'), ch, bm, go);
}
function questionMedecin(){
  const t=el('textarea','champ'); t.setAttribute('aria-label','Question'); t.maxLength=300; t.placeholder='Ex. : faut-il changer l\'heure du comprimé du soir ?';
  const envoyer=bouton('Envoyer au médecin','b b-plein b-large',async()=>{
    const texte=t.value.trim(); if(texte.length<2) return;
    const [ok, r]=await appel('/proche/questions', corpsJson('POST',{texte}));
    feuille(el('h3','', ok?'Question envoyée':'La question n\'a pas été envoyée'), el('div','txt', ok?r.message:'Réessayez dans un instant.'), bouton('Fermer','b b-doux b-large',fermer));
  });
  feuille(el('h3','','Une question pour son médecin'), t, el('div','txt','Le médecin la verra au prochain contrôle, avec la mention « posée par le proche ».'), envoyer);
  t.focus();
}

async function voir(){
  const [ok, d] = await appel('/aidant/alertes', corpsJson('POST',{code}));
  if(!ok){ const etait=code; code=''; ENTETES={}; try{ if(localStorage.getItem(CLE)===etait) localStorage.removeItem(CLE); }catch(e){}
    return accueil('Ce code est invalide ou a été retiré. Demandez un nouveau code à votre proche.'); }
  ENTETES={'X-Code-Proche':code};
  PRENOM=(d.patient||'').replace(/\s*\((fictif|fictive)\)\s*/,'');
  const g=d.gestion||{};
  const haut=el('header','haut proche'); haut.append(el('h1','salut',PRENOM), el('p','date','Sa journée, mise à jour à chaque ouverture.'));
  const items=actionnables(d.rappels), faits=items.filter(r=>r.fait).length;
  const centre=el('section','centre'); centre.append(anneau(items, String(faits), items.length?'sur '+items.length+' aujourd\'hui':'rien de prévu', ''));
  const zone=[haut, centre];
  zone.push(carteInstallation('Soyez prévenu sur ce téléphone si '+PRENOM+' ne confirme pas une prise ou si son sucre est bas.', '/aidant/abonner', {code}));
  if(d.alertes.length){
    zone.push(el('h2','titre','À vérifier')); const s=el('div','section');
    for(const a of d.alertes){ const x=el('div', a.gravite==='importante'?'alerte forte':'avis'); x.append(el('p','',a.texte)); s.append(x); }
    zone.push(s);
  } else { zone.push(el('div','bulle','Rien à signaler pour le moment.')); }

  // Saisir pour lui : le patient sans smartphone
  zone.push(el('h2','titre','Saisir pour '+PRENOM));
  const gs=el('div','gestion');
  gs.append(el('p','intro','Si '+PRENOM+' n\'a pas de smartphone, saisissez à sa place : le médecin verra que la saisie vient de vous.'));
  if(!g.plan){ const a=el('div','avis'); a.append(el('p','','Son plan n\'est pas encore saisi : commencez par photographier son ordonnance.')); gs.append(a); }
  const g4=el('div','grille4');
  for(const [ic, lib, f] of [['mesure','Son lecteur de glycémie',()=>choisirMoment(null)],
                             ['carnet','La feuille du médecin',()=>photographierPapier('feuille')],
                             ['plan','Son ordonnance',()=>photographierPapier('ordonnance')],
                             ['bulle','Une question au médecin',questionMedecin]]){
    const b=bouton('', 'b-carte', f); b.append(icone(ic), el('span','',lib)); g4.append(b);
  }
  gs.append(g4); zone.push(gs);
  if(g.questions_avant_controle && !Object.keys(g.reponses_deja||{}).length) zone.push(...await blocQuestions());

  zone.push(el('h2','titre','Sa journée'));
  if(!d.rappels.length) zone.push(el('p','vide','Rien de prévu aujourd\'hui.'));
  for(const r of d.rappels){
    const a=el('div','actions');
    if(r.type==='prise' && !r.fait) a.append(bouton('Je confirme : c\'est pris','b b-plein',async()=>{
      await appel('/aidant/prise', corpsJson('POST',{code, cle:r.cle, statut:'pris'})); voir(); }));
    if(r.type==='mesure' && !r.fait) a.append(bouton('Saisir sa mesure','b b-plein',()=>choisirMoment(r.colonne)));
    zone.push(carteRappel(r, a));
  }
  const fin=el('div','section'); fin.style.marginTop='16px';
  fin.append(bouton('Actualiser','b b-doux b-large',voir));
  const ou=bouton('Oublier ce code sur ce téléphone','lien-proche',oublier); fin.append(ou);
  zone.push(fin);
  document.getElementById('vue').replaceChildren(...zone);
}
const [memorise, nouveau]=lireCode();
if(memorise){ code=memorise; if(nouveau) retenir(code); voir(); } else accueil();
setInterval(()=>{ if(code && !document.hidden && document.getElementById('voile').hidden) voir(); }, 120000);
