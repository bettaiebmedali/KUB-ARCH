# TP 13 — Projet final : le Catalogue en production, en trois tiers

**Durée : 75 minutes, en binôme ou en trinôme.**
**Objectif :** déployer une application d'entreprise complète dans son propre espace de noms : l'application web sans état (Deployment, 3 répliques), sa base PostgreSQL avec état (StatefulSet et volume persistant) et sa base en mémoire Redis (cache et compteur), reliées par des Services et configurées par une ConfigMap et un Secret. Puis l'exploiter : persistance, mise à jour sans interruption, gestion du cluster.

## Étape 1 — Lire l'architecture (10 min)

```bash
cd ~/kit/tp13-projet
ls
```

| Fichier | Objets | Rôle |
|---|---|---|
| `00-namespace.yaml` | Namespace `catalogue-prod` | Isoler le projet |
| `10-base-secret.yaml` | Secret `base-identifiants` | Utilisateur, mot de passe et nom de la base |
| `11-base-init.yaml` | ConfigMap `base-init` | Script SQL de création des tables |
| `12-base.yaml` | Service headless `base`, StatefulSet `base` | PostgreSQL, un volume persistant par pod |
| `20-cache.yaml` | Deployment et Service `cache` | Redis |
| `30-web-config.yaml` | ConfigMap `web-config` | Adresses de la base et du cache, message d'accueil |
| `31-web.yaml` | Deployment `web`, Service NodePort `web` | L'application, 3 répliques, port 30090 |

Les préfixes numériques fixent l'ordre d'application : l'espace de noms d'abord, la configuration avant ce qui la consomme.

## Étape 2 — Tout déployer en une commande (10 min)

```bash
kubectl apply -f .
kubectl config set-context --current --namespace=catalogue-prod
kubectl get all,pvc
kubectl rollout status statefulset/base
kubectl rollout status deployment/web
curl -s http://$(minikube ip):30090/; echo
curl -s http://$(minikube ip):30090/ready; echo
```

**Résultat attendu :** le pod `base-0` (nom stable, numéroté), un pod `cache-…`, trois pods `web-…`, une réclamation de volume `donnees-base-0` à l'état `Bound`. `/ready` répond `"base": "ok"` et `"cache": "ok"`.

## Étape 3 — Le cache et le compteur partagés (5 min)

```bash
for i in 1 2; do curl -s http://$(minikube ip):30090/formations | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["cache"], d["source"], d["pod"])'; done
for i in 1 2 3; do curl -s http://$(minikube ip):30090/visites; echo; done
```

**Résultat attendu :** `MISS postgresql` puis `HIT postgresql` ; le compteur de visites augmente quel que soit le pod qui répond (`"stockage": "redis"`).

## Étape 4 — Les données survivent au pod (10 min)

```bash
kubectl exec base-0 -- psql -U catalogue -d catalogue \
  -c "INSERT INTO formation VALUES ('GIT01', 'Git : versionner son code', 890, 1);"
kubectl delete pod base-0
kubectl get pods -w                    # base-0 revient, avec le même nom ; Ctrl+C
kubectl exec base-0 -- psql -U catalogue -d catalogue -c "SELECT code, titre FROM formation ORDER BY code;"
sleep 31
curl -s http://$(minikube ip):30090/formations | python3 -c 'import sys,json; print([f["code"] for f in json.load(sys.stdin)["formations"]])'
```

**Résultat attendu :** le StatefulSet recrée `base-0` et lui rattache **le même** volume `donnees-base-0` : la formation `GIT01` est toujours là, et l'application la sert (après expiration du cache de 30 secondes).

## Étape 5 — Mettre à jour sous trafic, sans aucune erreur (15 min)

Dans un **deuxième terminal**, comptez les réponses pendant la mise à jour :

```bash
for i in $(seq 1 160); do curl -s -o /dev/null -w "%{http_code}\n" --max-time 2 http://$(minikube ip):30090/; sleep 0.25; done | sort | uniq -c
```

Dans le premier terminal, en même temps :

```bash
kubectl set image deployment/web web=catalogue:2.0.0
kubectl annotate deployment/web kubernetes.io/change-cause="Version 2.0.0" --overwrite
kubectl rollout status deployment/web
kubectl rollout history deployment/web
```

**Résultat attendu :** 160 réponses `200`, aucun échec. Ouvrez `31-web.yaml` et repérez les trois réglages qui le permettent : `maxUnavailable: 0`, la sonde de disponibilité sur `/ready`, et la pause `preStop` de 5 secondes. Sans cette pause, un pod peut s'arrêter avant d'avoir été retiré du Service : lors de la préparation de ce TP, la même mesure sans `preStop` donnait 5 échecs sur 120 requêtes.

## Étape 6 — Changer la configuration (5 min)

```bash
kubectl patch configmap web-config --type merge -p '{"data":{"MESSAGE_ACCUEIL":"Catalogue de production, version de décembre"}}'
kubectl rollout restart deployment/web
kubectl rollout status deployment/web
curl -s http://$(minikube ip):30090/; echo
```

**Résultat attendu :** `rollout restart` relance progressivement tous les pods, qui relisent leurs variables : le nouveau message apparaît, sans interruption.

## Étape 7 — Gérer le cluster (12 min)

```bash
kubectl top nodes
kubectl top pods
kubectl scale deployment web --replicas=5
kubectl cordon minikube
kubectl get nodes                                  # Ready,SchedulingDisabled
kubectl scale deployment web --replicas=6
kubectl get pods -l tier=web                       # le 6e pod reste Pending
kubectl describe $(kubectl get pods -l tier=web --field-selector=status.phase=Pending -o name) | tail -3
kubectl uncordon minikube
kubectl get pods -l tier=web                       # il est placé
kubectl get events --sort-by=.lastTimestamp | tail -8
```

**Résultat attendu :** un nœud « cordonné » n'accepte plus de nouveaux pods, mais garde ceux qu'il a : c'est la première étape d'une maintenance (on « draine » ensuite le nœud avec `kubectl drain` sur un cluster de plusieurs nœuds). Le pod en attente indique la raison dans ses événements, puis il est placé dès le `uncordon`.

## Étape 8 — Nettoyage (3 min)

```bash
kubectl config set-context --current --namespace=default
kubectl delete namespace catalogue-prod
kubectl get pv
```

Supprimer l'espace de noms supprime tout ce qu'il contient, y compris la réclamation de volume ; avec la classe de stockage de Minikube, le volume lui-même est alors effacé.

## Pour aller plus loin

- Passez le StatefulSet `base` à 2 répliques et observez `base-1` : son propre volume, mais une base **vide**. Répliquer PostgreSQL demande un opérateur dédié (CloudNativePG, par exemple), pas un simple `replicas: 2`.
- Ajoutez une sonde de démarrage (`startupProbe`) au Deployment `web`.
