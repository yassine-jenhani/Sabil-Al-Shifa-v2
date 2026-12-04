// Rapport : impression et question sur le carnet (la réponse est calculée par le serveur, affichée en texte brut).
document.getElementById('imprimer').addEventListener('click', () => window.print());
const formulaire = document.getElementById('form-question');
if (formulaire) {
  const pid = Number(document.body.dataset.pid);
  formulaire.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const sortie = document.getElementById('r');
    const r = await fetch('/question/' + pid, {method: 'POST', headers: {'Content-Type': 'application/json'},
                                               body: JSON.stringify({texte: document.getElementById('q').value})});
    let j = null; try { j = await r.json(); } catch (e) { /* réponse vide */ }
    sortie.textContent = r.ok && j ? j.reponse + (j.sources.length ? '\n\nMesures sources : ' + j.sources.join(', ') : '')
                                   : 'Question invalide.';
  });
}
