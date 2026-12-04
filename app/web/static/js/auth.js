// Connexion et inscription : les champs sont écrits par le gabarit ; ce script envoie le formulaire en JSON.
const formulaire = document.getElementById('f');
formulaire.addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const d = {};
  for (const x of formulaire.querySelectorAll('#champs input')) d[x.name] = x.type === 'checkbox' ? x.checked : x.value.trim();
  if (d.annee_naissance) d.annee_naissance = parseInt(d.annee_naissance, 10); else delete d.annee_naissance;
  const [ok, r] = await appel(formulaire.dataset.api, corpsJson('POST', d));
  if (ok && r.redirection) { location.href = r.redirection; return; }
  if (ok && r.code_proche) {   // compte créé par le proche : son code est montré une fois, puis son espace
    const prenom = r.prenom.replace(/\s*\((fictif|fictive)\)\s*/, '');
    formulaire.replaceChildren(el('h1', '', 'Le compte de ' + prenom + ' est prêt'), el('p', '', 'Votre code de proche :'),
      el('div', 'code', r.code_proche), el('p', '', r.avertissement),
      bouton('Ouvrir son espace', 'b b-plein b-large', () => {
        try { sessionStorage.setItem('shifa_code_proche', r.code_proche); } catch (e) { /* navigation privée */ }
        location.href = '/aidant';
      }));
    return;
  }
  const det = r && r.detail;
  document.getElementById('err').textContent = typeof det === 'string' ? det : 'Vérifiez les champs et réessayez.';
});
