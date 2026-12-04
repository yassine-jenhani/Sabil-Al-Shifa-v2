// --- Saisie commune au patient et à son proche : feuille qui monte du bas, photo du lecteur, papier du médecin ---
// Chaque page définit API (adresses : /mesures… pour le patient, /proche/… pour le proche) et APRES (quoi rafraîchir).
let attente=null;
function selon(patient, proche){ return API.qui==='proche' ? proche : patient; }
function feuille(...enfants){
  const f=document.getElementById('feuille'); f.replaceChildren(el('div','poignee'), ...enfants);
  document.getElementById('voile').hidden=false;
}
function fermer(){ document.getElementById('voile').hidden=true; attente=null; }
document.getElementById('voile').onclick=(e)=>{ if(e.target.id==='voile') fermer(); };
function mesurer(moment, repas, contexte){ attente={moment,repas,contexte}; document.getElementById('photo').click(); }
function maintenantLocal(){ const d=new Date(); return new Date(d-d.getTimezoneOffset()*60000).toISOString().slice(0,16); }
// L'heure de la mesure : celle de l'écran du lecteur quand elle est sûre. Le proche peut la corriger
// (il saisit souvent après coup) ; le patient garde l'écran simple.
function blocHeure(){
  const lu=attente.heureLecteur||null;
  attente.heure=lu; attente.sourceHeure=lu?'lecteur':'telephone';
  if(API.qui!=='proche') return [];
  const max=maintenantLocal(), i=el('input','champ'); i.type='datetime-local'; i.max=max; i.value=lu||max;
  i.setAttribute('aria-label','Date et heure de la mesure'); attente.heure=i.value;
  i.onchange=()=>{ let x=i.value||max; if(x>maintenantLocal()) x=maintenantLocal(); i.value=x; attente.heure=x; attente.sourceHeure=(x===lu)?'lecteur':'telephone'; };
  const b=el('div','heure-mesure');
  b.append(el('div','sous', lu?'Heure lue sur l\'écran du lecteur :':'Date et heure de la mesure (corrigez si ce n\'était pas maintenant) :'), i);
  return [b];
}
document.getElementById('photo').onchange = async (ev)=>{
  const f=ev.target.files[0]; if(!f||!attente) return;
  feuille(el('h3','',selon('Je lis votre lecteur…','Je lis son lecteur…')));
  const fd=new FormData(); fd.append('photo', f);
  const [ok, l] = await appel(API.lirePhoto,{method:'POST',body:fd}); ev.target.value='';
  if(!attente) return;
  attente.heureLecteur=(ok && l.heure && l.heure.source==='lecteur' && !l.heure.a_confirmer) ? l.heure.valeur : null;
  const alertes=(l&&l.alertes||[]).map(a=>{const x=el('div','alerte forte'); x.append(el('p','',a)); return x;});
  if(ok && (l.hors_plage==='LO'||l.hors_plage==='HI')){
    feuille(el('h3','','Le lecteur affiche '+l.hors_plage), ...alertes, ...blocHeure(),
            bouton('Enregistrer « '+l.hors_plage+' »','b b-plein b-large',()=>envoyer({borne:l.hors_plage, unite:l.unite||'g/L'})));
    return;
  }
  if(!ok || !l.lisible || l.valeur===null){ return saisie(l&&l.unite, "Je n'arrive pas à lire l'écran. Tapez la valeur affichée :"); }
  const a=el('div','actions');
  a.append(bouton("C'est juste",'b b-plein',()=>envoyer({valeur:l.valeur, unite:l.unite, corrigee:false})),
           bouton('Modifier','b b-doux',()=>saisie(l.unite, 'Tapez la valeur affichée par le lecteur :')));
  a.style.justifyContent='center';
  feuille(el('h3','','Le lecteur affiche'), el('div','valeur',String(l.valeur).replace('.',',')), el('div','unite',l.unite||''), ...alertes, ...blocHeure(), a);
};
function saisie(unite, message){
  const i=el('input','champ'); i.type='number'; i.step='0.01'; i.inputMode='decimal'; i.setAttribute('aria-label','Valeur');
  feuille(el('h3','',message), i, el('div','unite',unite||'g/L'), ...blocHeure(),
          bouton('Enregistrer','b b-plein b-large',()=>envoyer({valeur:parseFloat(i.value), unite:unite||'g/L', corrigee:true})));
  i.focus();
}
async function envoyer(extra){
  const corps=API.corpsMesure({moment:attente.moment, repas:attente.repas, contexte:attente.contexte, ...extra});
  if(attente.heure){ corps.heure=attente.heure; corps.source_heure=attente.sourceHeure; }
  const [ok, r] = await appel(API.mesures, corpsJson('POST', corps));
  if(!ok || r.ok===false){ feuille(el('h3','',(r&&r.message)||'La valeur n\'a pas été enregistrée. Vérifiez-la et recommencez.'), bouton('Fermer','b b-doux b-large',fermer)); return; }
  if(r.alertes && r.alertes.length){
    feuille(el('h3','','Mesure enregistrée'), ...r.alertes.map(t=>{const x=el('div','alerte forte'); x.append(el('p','',t)); return x;}),
            bouton("J'ai compris",'b b-plein b-large',()=>{fermer(); APRES.mesure();}));
  } else { fermer(); APRES.mesure(); }
}

// --- Avant le contrôle : les questions du médecin ---
async function blocQuestions(){
  const [, q] = await appel('/pre-controle/questions');
  const h=el('h2','titre',selon('Avant votre contrôle','Avant son contrôle')), z=el('div','questions'), rep={};
  if(API.qui==='proche') z.append(el('p','note-haut','Posez-lui ces questions, au téléphone si besoin, et notez ses réponses. Le médecin verra qu\'elles ont été notées par vous.'));
  for(const x of q.questions){
    const c=el('div','q'); c.append(el('div','',x.texte)); const ch=el('div','choix');
    for(const [val,t] of [['oui','Oui'],['non','Non'],['ne_sait_pas',selon('Je ne sais pas','Ne sait pas')]]){
      const b=bouton(t,'puce',()=>{rep[x.code]=val; for(const bb of ch.children) bb.setAttribute('aria-pressed','false'); b.setAttribute('aria-pressed','true');});
      b.setAttribute('aria-pressed','false'); ch.append(b);
    }
    c.append(ch); z.append(c);
  }
  z.append(el('p','note', API.qui==='proche' ? 'Si '+PRENOM+' se sent mal maintenant, n\'attendez pas le contrôle : appelez son médecin ou le SAMU (190).' : q.texte));
  z.append(bouton(selon('Envoyer mes réponses','Envoyer ses réponses'),'b b-plein b-large',async()=>{
    await appel(API.preControle, corpsJson('PUT',{reponses:rep}));
    z.replaceChildren(el('div','bulle',selon('Merci, vos réponses seront montrées à votre médecin.','Merci, ses réponses seront montrées à son médecin.')));
  }));
  return [h, z];
}

// --- IA 1 : lire le papier du médecin (feuille du contrôle, ordonnance) ---
let papierCible=null, photoPapier=null;
function apercu(){ if(!photoPapier) return el('div'); const i=el('img','apercu'); i.src=photoPapier; i.alt='La photo, pour comparer'; return i; }
function photographierPapier(cible){ papierCible=cible; document.getElementById('papier').click(); }
document.getElementById('papier').onchange=async(ev)=>{
  const f=ev.target.files[0]; if(!f) return;
  if(photoPapier) URL.revokeObjectURL(photoPapier); photoPapier=URL.createObjectURL(f);
  feuille(el('h3','', papierCible==='feuille'?selon('Je lis votre feuille…','Je lis la feuille…'):selon('Je lis votre ordonnance…','Je lis l\'ordonnance…')));
  const fd=new FormData(); fd.append('photo', f);
  const [ok, r]=await appel(papierCible==='feuille'?API.feuille:API.ordonnance, {method:'POST', body:fd}); ev.target.value='';
  if(!ok || !r.lisible) return feuille(el('h3','', (r&&r.probleme)||"Je n'arrive pas à lire cette photo."), el('div','txt','Reprenez la photo bien à plat, avec de la lumière.'), bouton('Fermer','b b-doux b-large',fermer));
  papierCible==='feuille' ? confirmerFeuille(r) : confirmerOrdonnance(r);
};
function ligneChoix(titre, sous, attention, actif, coche, quand){
  const b=bouton('', 'prop', ()=>{ coche=!coche; b.setAttribute('aria-pressed', String(coche)); quand(coche); });
  const c=el('span','coche'); c.append(icone('fait')); const t=el('span'); t.append(el('div','nom',titre), el('div','sous'+(attention?' att':''), sous));
  b.append(c, t); b.setAttribute('aria-pressed', String(coche)); if(!actif) b.disabled=true; return b;
}
function confirmerFeuille(r){
  const choix=r.propositions.map(p=>({p, on:p.coche, ok:!!(p.jour && p.g_l!==null && p.colonne!=='inconnue')}));
  const liste=el('div','liste');
  for(const x of choix){ const p=x.p;
    const titre=(p.jour?dateFr(p.jour,{day:'numeric',month:'short'}):p.jour_ecrit)+', '+p.libelle.toLowerCase()+' : '+(p.g_l!==null?virgule(p.g_l):p.valeur_ecrite);
    const sous=p.deja_dans_le_carnet?'Déjà dans le carnet':(p.raisons.length?'À vérifier : '+p.raisons.join(', '):'Écrit sur la feuille : '+p.valeur_ecrite);
    liste.append(ligneChoix(titre, sous, p.raisons.length>0, x.ok, x.on, val=>x.on=val)); }
  const blocs=[el('h3','','J\'ai lu '+r.propositions.length+' valeurs'), apercu(), el('div','txt','Cochez celles qui sont justes, en comparant avec la photo.')];
  if(r.note) blocs.push(el('div','txt',r.note));
  blocs.push(liste, bouton(selon('Ajouter au carnet','Ajouter à son carnet'),'b b-plein b-large', async()=>{
    const lignes=choix.filter(x=>x.on && x.ok).map(x=>({jour:x.p.jour, colonne:x.p.colonne, g_l:x.p.g_l})); if(!lignes.length) return;
    const [, r2]=await appel(API.feuilleEnregistrer, corpsJson('POST',{lignes}));
    feuille(el('h3','', r2.ajoutees.length+' mesures ajoutées au carnet'), el('div','txt',r2.note), bouton(APRES.carnet[0],'b b-plein b-large',()=>{fermer(); APRES.carnet[1]();}));
  }));
  feuille(...blocs);
}
const HEURES_TYPES=[['Matin','08:00'],['Midi','13:00'],['Soir','20:00'],['Coucher','22:00']];
function confirmerOrdonnance(r){
  const blocs=[el('h3','','Ordonnance lue'), apercu(), el('div','txt',r.avertissement)], liste=el('div','liste');
  const choix=r.prises.map(p=>({p, on:p.heures.length>0 && p.classe!==null}));
  for(const x of choix){ const p=x.p, bloc=el('div');
    const sous=[p.classe||'Nom non reconnu', p.consigne?('Ordonnance : '+p.consigne):'', ...p.a_verifier].filter(Boolean).join(' ; ');
    const titre=()=>p.medicament+(p.heures.length?' à '+p.heures.join(', '):'');
    const ligne=ligneChoix(titre(), sous, p.a_verifier.length>0, p.heures.length>0, x.on, val=>x.on=val); bloc.append(ligne);
    if(!p.heures.length){ const ch=el('div','choix');
      for(const [lib,h] of HEURES_TYPES){ const b=bouton(lib,'puce',()=>{ p.heures=[h]; for(const bb of ch.children) bb.setAttribute('aria-pressed','false'); b.setAttribute('aria-pressed','true');
        ligne.disabled=false; x.on=true; ligne.setAttribute('aria-pressed','true'); ligne.querySelector('.nom').textContent=titre(); }); b.setAttribute('aria-pressed','false'); ch.append(b); }
      bloc.append(ch); }
    liste.append(bloc); }
  let ctrlOn=!!r.controle;
  if(r.controle) liste.append(ligneChoix('Prochain contrôle : '+dateFr(r.controle,{weekday:'long',day:'numeric',month:'long'}), 'Date lue sur l\'ordonnance', true, true, true, val=>ctrlOn=val));
  blocs.push(liste, bouton(selon('Enregistrer dans mon plan','Enregistrer dans son plan'),'b b-plein b-large', async()=>{
    const [okp, ancien]=await appel(API.plan); const plan=okp?ancien:{prises:[], controles:[]};
    const nouvelles=choix.filter(x=>x.on && x.p.heures.length).map(x=>({code:x.p.code, medicament:x.p.medicament, heures:x.p.heures, consigne:x.p.consigne, verifie_par_medecin:false}));
    plan.prises=[...plan.prises, ...nouvelles]; if(ctrlOn && !plan.controles.includes(r.controle)) plan.controles=[...plan.controles, r.controle];
    const [ok, r2]=await appel(API.plan, corpsJson('PUT', plan));
    if(!ok) return feuille(el('h3','','Le plan n\'a pas été enregistré'), el('div','txt', JSON.stringify((r2&&r2.detail)||'')), bouton('Fermer','b b-doux b-large',fermer));
    feuille(el('h3','', nouvelles.length+' médicament(s) ajouté(s) '+selon('à votre plan','à son plan')), el('div','txt',r2.avertissement), bouton(APRES.plan[0],'b b-plein b-large',()=>{fermer(); APRES.plan[1]();}));
  }));
  feuille(...blocs);
}
