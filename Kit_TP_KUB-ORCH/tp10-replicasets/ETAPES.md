# TP 10 — ReplicaSets : le nombre de pods garanti, à la main puis automatiquement

**Durée : 30 minutes, en binôme.**
**Objectif :** confier trois pods du Catalogue à un ReplicaSet, constater l'autoréparation, passer à l'échelle de façon impérative puis déclarative, et laisser un autoscaler (HPA) ajuster le nombre de pods selon la charge.

```bash
cd ~/kit/tp10-replicasets
kubectl apply -f replicaset.yaml
kubectl apply -f ~/kit/tp09-services/service-catalogue.yaml
kubectl get rs catalogue
kubectl get pods -l app=catalogue
```

## Étape 1 — L'autoréparation (6 min)

```bash
kubectl delete pod $(kubectl get pods -l app=catalogue -o jsonpath='{.items[0].metadata.name}')
kubectl get pods -l app=catalogue          # un nouveau pod, déjà en création
kubectl run intrus --image=catalogue:1.0.0 -l app=catalogue,tier=web
kubectl get pods -l app=catalogue
kubectl describe rs catalogue | tail -3
```

**Résultat attendu :** le pod supprimé est remplacé immédiatement. Le pod `intrus` porte les labels du sélecteur : le ReplicaSet compte 4 pods pour 3 demandés et en supprime un, ici l'intrus (`Deleted pod: intrus`). Un ReplicaSet ne connaît ses pods que par leurs labels.

## Étape 2 — Passer à l'échelle : impératif contre déclaratif (6 min)

```bash
kubectl scale rs catalogue --replicas=5
kubectl get rs catalogue                   # DESIRED 5
kubectl apply -f replicaset.yaml
kubectl get rs catalogue                   # DESIRED 3 : le fichier fait foi
```

Modifiez `replicas: 3` en `replicas: 4` dans `replicaset.yaml`, puis `kubectl apply -f replicaset.yaml`.

**Résultat attendu :** `kubectl scale` est immédiat mais n'est écrit nulle part ; le prochain `apply` remet la valeur du fichier. En équipe, on modifie le fichier versionné.

## Étape 3 — L'autoscaling horizontal (15 min)

```bash
kubectl top pods -l app=catalogue
kubectl apply -f hpa.yaml
kubectl get hpa catalogue                  # TARGETS cpu: 1%/50% après une minute
```

Dans un **deuxième terminal**, générez de la charge :

```bash
kubectl run charge --image=busybox:1.37 --restart=Never -- \
  sh -c 'while true; do wget -qO- "http://catalogue/charge?ms=300" > /dev/null; done'
```

Dans le premier terminal :

```bash
kubectl get hpa catalogue -w               # Ctrl+C quand REPLICAS atteint 6
kubectl get pods -l app=catalogue
kubectl describe hpa catalogue | tail -5
```

Arrêtez la charge : `kubectl delete pod charge`.

**Résultat attendu :** l'utilisation de CPU dépasse largement 50 % de la demande (100m) ; en une à deux minutes, l'autoscaler monte à 6 pods, son maximum. Après l'arrêt de la charge, il redescend à 2, son minimum, au bout d'environ 5 minutes : c'est sa fenêtre de stabilisation, qui évite les oscillations.

> Le pourcentage est calculé par rapport aux `requests`, pas aux `limits` : sans `requests` de CPU, l'autoscaler ne peut pas fonctionner (`TARGETS <unknown>`).

## Nettoyage (3 min)

```bash
kubectl delete -f hpa.yaml -f replicaset.yaml
kubectl delete -f ~/kit/tp09-services/service-catalogue.yaml
kubectl delete pod charge --ignore-not-found
```

En pratique, on ne crée presque jamais de ReplicaSet directement : un Deployment les crée et les gère pour vous (TP 12). Le ReplicaSet a lui-même remplacé l'ancien ReplicationController.
