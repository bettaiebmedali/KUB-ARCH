# Défi de dépannage — cinq pods cassés, cinq enquêtes

**Durée : 40 minutes en petits groupes (salles Teams), puis 20 minutes de correction en commun.**
**Objectif :** appliquer la méthode de dépannage sur cinq pannes typiques, trouver la cause de chacune et la corriger.

## Règles du jeu

- Chaque groupe désigne un pilote (il partage son écran dans la salle) et un rapporteur (il note les réponses).
- Ne lisez pas le dossier `solutions/` avant la correction.
- Pour chaque pod, notez dans le tableau : le **symptôme**, la **commande** qui vous a donné l'indice, la **cause** et la **correction**.

## Mise en place

```bash
cd ~/kit/defi-depannage
kubectl apply -f .
kubectl get pods -l defi=depannage -w     # observez 1 à 2 minutes, puis Ctrl+C
```

## La méthode

1. `kubectl get pods` : quel est le symptôme (STATUS, READY, RESTARTS) ?
2. `kubectl describe pod <nom>` : que disent les **Events**, en bas ?
3. `kubectl logs <nom>` et `kubectl logs <nom> --previous` : que dit le programme ?
4. Corrigez le fichier, puis `kubectl delete pod <nom>` et `kubectl apply -f <fichier>`.

## Tableau de restitution

| Pod | Symptôme | Commande qui a donné l'indice | Cause | Correction |
|---|---|---|---|---|
| casse-1 | | | | |
| casse-2 | | | | |
| casse-3 | | | | |
| casse-4 | | | | |
| casse-5 | | | | |

## Bonus pour les groupes rapides

- Pourquoi `casse-4` démarre-t-il tout seul, sans être recréé, dès que l'objet manquant existe ?
- Pour `casse-3`, quelle différence feriez-vous si la même erreur de chemin touchait la sonde de disponibilité (readiness) au lieu de la sonde de vivacité (liveness) ?

## Nettoyage

```bash
kubectl delete pods -l defi=depannage
kubectl delete configmap catalogue-reglages --ignore-not-found
```
