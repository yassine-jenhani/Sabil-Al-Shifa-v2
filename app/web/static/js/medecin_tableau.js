function mini(remplies, attendues){
  const items=[...Array(attendues||0)].map((_,i)=>({fait:i<remplies}));
  const s=anneau(items, String(remplies), 'sur '+(attendues||0), ''); s.setAttribute('class','mini'); return s;
}
async function charger(){
  const [ok, d]=await appel('/api/medecin/patients'); if(!ok){ location.href='/medecin/connexion'; return; }
  document.getElementById('qui').textContent=d.medecin.nom; document.getElementById('titre').textContent='Bonjour, '+d.medecin.nom;
  const a_voir=d.patients.filter(p=>p.points.bas||p.points.malaises||p.points.non_confirmees||p.points.questions).length;
  document.getElementById('resume').textContent=d.patients.length+' patient(s) suivi(s)'+(d.patients.length?(' ; '+a_voir+' avec des points à vérifier.'):'. Ajoutez votre premier patient avec son code.');
  const g=document.getElementById('grille'); g.replaceChildren();
  for(const p of d.patients){
    const c=el('a','fiche-patient'); c.href='/medecin/patient/'+p.id;
    const t=el('div'); t.append(el('h3','',p.prenom), el('div','meta',[p.age?p.age+' ans':null, p.type, p.controle?'contrôle le '+dateFr(p.controle,{day:'numeric',month:'long'}):'pas de contrôle prévu'].filter(Boolean).join(', ')));
    c.append(t, mini(p.cycle.remplies, p.cycle.attendues));
    const pa=el('div','pastilles');
    if(p.points.bas) pa.append(el('span','p-bas', p.points.bas+' valeur(s) basse(s)'));
    if(p.points.malaises) pa.append(el('span','p-bas', p.points.malaises+' malaise(s)'));
    if(p.points.non_confirmees) pa.append(el('span','p-prise', p.points.non_confirmees+' prise(s) non confirmée(s)'));
    if(p.points.questions) pa.append(el('span','p-q', p.points.questions+' question(s)'));
    if(!pa.childElementCount) pa.append(el('span','p-ok','Rien à signaler'));
    if(p.saisi_par_proche) pa.append(el('span','p-proche','Saisi par un proche'));
    c.append(pa); g.append(c);
  }
  const aj=el('div','ajout'); const i=el('input','champ'); i.placeholder='Code du patient'; i.setAttribute('aria-label','Code du patient'); i.style.letterSpacing='3px';
  const err=el('div','erreur'); aj.append(el('h3','','Ajouter un patient'), el('div','txt','Entrez le code qu\'il a créé dans son application.'), i, err);
  aj.append(bouton('Ajouter','b b-plein b-large', async()=>{ const [ok, r]=await appel('/api/medecin/ajouter-patient', corpsJson('POST',{code:i.value.trim()}));
    if(ok) charger(); else err.textContent=(r&&r.detail)||'Code invalide.'; })); aj.lastChild.style.marginTop='12px';
  g.append(aj);
}
document.getElementById('sortir').onclick=async()=>{ await appel('/api/deconnexion',{method:'POST'}); location.href='/medecin'; };
charger();
