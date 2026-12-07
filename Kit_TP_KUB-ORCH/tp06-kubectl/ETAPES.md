# TP 6 — Les commandes essentielles de kubectl

**Durée : 30 minutes, en binôme.**
**Objectif :** travailler dans un espace de noms dédié, manipuler les contextes, créer, lire, modifier et supprimer des objets (CRUD) de façon impérative puis déclarative, et connaître les quatre commandes de dépannage.

## Étape 1 — Espaces de noms et contextes (7 min)

```bash
kubectl get namespaces
kubectl create namespace formation
kubectl config get-contexts
kubectl config set-context --current --namespace=formation
kubectl config view --minify -o jsonpath='{..namespace}'; echo
kubectl get pods                  # No resources found in formation namespace.
kubectl get pods -n kube-system   # -n : un autre espace de noms, ponctuellement
```

**Résultat attendu :** `formation` devient l'espace de noms par défaut du contexte `minikube`. Toutes les commandes suivantes y travaillent sans `-n`.

## Étape 2 — Créer et lire : l'impératif (6 min)

```bash
kubectl run web --image=catalogue:1.0.0 --port=5000
kubectl create configmap reglages --from-literal=couleur=bleu
kubectl get pods,configmaps
kubectl get pod web -o wide
kubectl get pod web -o yaml | head -25
kubectl describe pod web | tail -12
```

**Résultat attendu :** le pod `web` est `Running`. `-o yaml` montre l'objet complet tel que l'API le stocke ; `describe` résume et termine par les **événements** (Scheduled, Pulled, Created, Started).

## Étape 3 — Le déclaratif : un manifeste versionnable (8 min)

```bash
kubectl run api --image=catalogue:1.0.0 --port=5000 --dry-run=client -o yaml > pod-api.yaml
cat pod-api.yaml
kubectl apply -f pod-api.yaml
kubectl apply -f pod-api.yaml          # pod/api unchanged : l'opération est idempotente
kubectl explain pod.spec.containers.ports
```

Modifiez `pod-api.yaml` : ajoutez sous `metadata.labels` la ligne `env: recette`, puis :

```bash
kubectl diff -f pod-api.yaml
kubectl apply -f pod-api.yaml
kubectl get pod api --show-labels
```

**Résultat attendu :** `--dry-run=client -o yaml` produit un manifeste sans rien créer. `kubectl diff` affiche l'écart entre le fichier et le cluster avant de l'appliquer. Après `apply`, le pod porte l'étiquette `env=recette`.

## Étape 4 — Modifier et supprimer (4 min)

```bash
kubectl label pod web equipe=formation
kubectl annotate pod web description="pod du TP 6"
kubectl get pods -L equipe
kubectl delete -f pod-api.yaml
kubectl delete pod web
kubectl delete configmap reglages
```

## Étape 5 — Les quatre réflexes de dépannage (5 min)

```bash
kubectl run oups --image=catalogue:1.0.0 --command -- sh -c 'echo démarrage; exit 1'
kubectl get pods -w                         # Ctrl+C après quelques redémarrages
kubectl describe pod oups | grep -A8 Events
kubectl logs oups                           # le conteneur actuel
kubectl logs oups --previous                # le conteneur précédent, celui qui a planté
kubectl get events --sort-by=.lastTimestamp | tail -5
kubectl top pods -n kube-system             # grâce à metrics-server
kubectl delete pod oups
```

**Résultat attendu :** le pod passe par `Error` puis `CrashLoopBackOff`, avec un délai d'attente qui s'allonge entre deux redémarrages. `logs` affiche `démarrage` ; avec `--previous`, on lit la sortie du conteneur d'avant, celle qui explique le plantage. Retenez l'ordre : `get` → `describe` → `logs` → `events`.

## Nettoyage

Gardez l'espace de noms `formation` : les TP 7, 8 et le défi y travaillent.
