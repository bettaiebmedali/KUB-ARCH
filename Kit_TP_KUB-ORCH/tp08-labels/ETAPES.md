# TP 8 — Labels, sélecteurs et annotations

**Durée : 25 minutes, en binôme.**
**Objectif :** organiser des objets avec des labels, les retrouver avec des sélecteurs, les modifier en masse, et distinguer labels (pour sélectionner) et annotations (pour documenter).

```bash
cd ~/kit/tp08-labels
kubectl apply -f pods-labels.yaml
```

## Étape 1 — Afficher les labels (5 min)

```bash
kubectl get pods --show-labels
kubectl get pods -L env,version,tier
```

**Résultat attendu :** quatre pods. Avec `-L`, chaque label devient une colonne : la lecture est bien plus facile.

## Étape 2 — Sélectionner (8 min)

```bash
kubectl get pods -l env=production
kubectl get pods -l env=production,tier=web
kubectl get pods -l 'env in (recette)'
kubectl get pods -l 'version!=2.0.0' -L version
kubectl get pods -l 'tier notin (cache)'
kubectl get pods -l '!version'
```

**Résultat attendu :**
- `env=production` : `web-prod-1`, `web-prod-2` et `cache-prod` ;
- `env=production,tier=web` : seulement `web-prod-1` et `web-prod-2` (la virgule signifie ET) ;
- `version!=2.0.0` : tous sauf `web-prod-2`, y compris `cache-prod`, qui n'a pas de label `version` ;
- `!version` : seulement `cache-prod`.

## Étape 3 — Modifier en masse (6 min)

```bash
kubectl label pods -l env=production revue=2026-11
kubectl label pod web-prod-2 version=2.0.1 --overwrite
kubectl label pod web-recette revue-              # le tiret final retire le label (s'il existe)
kubectl get pods -L env,version,revue
```

**Résultat attendu :** les trois pods de production portent `revue=2026-11`. Sans `--overwrite`, la modification de `version` aurait été refusée : Kubernetes protège contre l'écrasement accidentel.

## Étape 4 — Les annotations (4 min)

```bash
kubectl annotate pod web-prod-1 equipe="catalogue@exemple.fr" ticket="CHG-1234"
kubectl describe pod web-prod-1 | grep -A3 Annotations
kubectl get pods -l equipe=catalogue@exemple.fr   # erreur : une annotation ne se sélectionne pas
```

**Résultat attendu :** les annotations apparaissent dans `describe`. La dernière commande est rejetée : la valeur contient `@`, interdit dans un label, et de toute façon les annotations ne servent pas à sélectionner. Labels : courts, pour trier et relier les objets. Annotations : libres, pour informer les humains et les outils.

## Nettoyage (2 min)

```bash
kubectl delete pods -l app=catalogue
kubectl get pods
```

**Résultat attendu :** une seule commande supprime les quatre pods, grâce à leur label commun `app=catalogue`.
