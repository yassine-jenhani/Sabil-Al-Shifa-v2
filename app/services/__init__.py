"""Cas d'usage : chaque service relie les règles du domaine à la base de données. Aucun service ne connaît HTTP :
les erreurs sont des exceptions métier, traduites en réponses HTTP par l'application."""
