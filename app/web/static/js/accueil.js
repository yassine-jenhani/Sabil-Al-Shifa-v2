const E=document.getElementById('entrees');
for(const [cls,ic,titre,txt,url] of [['r-patient','mesure','Je suis patient','Me connecter ou créer mon compte','/connexion'],
    ['r-proche','proches','Je suis un proche','Suivre la journée de mon proche avec son code','/aidant'],
    ['r-medecin','plan','Je suis médecin','Espace médecin : mes patients et leurs rapports','/medecin']]){
  const a=el('a','entree'); a.href=url; const r=el('span','rond '+cls); r.append(icone(ic)); const t=el('span'); t.append(el('b','',titre), el('span','txt',txt)); a.append(r,t); a.style.textDecoration='none'; a.style.color='inherit'; E.append(a);
}
function zoneInstallation(){
  const z=document.getElementById('installation'); z.replaceChildren();
  const autonome=window.matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  if(autonome) return;
  const b=bouton('', 'installer', async()=>{
    if(invitationInstall){ invitationInstall.prompt(); await invitationInstall.userChoice; invitationInstall=null; zoneInstallation(); return; }
    const ios=/iphone|ipad|ipod/i.test(navigator.userAgent);
    aide.textContent= ios ? "Sur iPhone : touchez le bouton Partager de Safari, puis « Sur l'écran d'accueil »."
                          : "Dans Chrome : ouvrez le menu ⋮, puis « Installer l'application » ou « Ajouter à l'écran d'accueil ».";
    aide.hidden=false;
  });
  b.append(icone('telecharger'), el('span','','Installer l\'application'));
  const aide=el('div','aide-ios'); aide.hidden=true;
  z.append(b, aide);
}
window.addEventListener('beforeinstallprompt', ()=>setTimeout(zoneInstallation, 0));
zoneInstallation();
