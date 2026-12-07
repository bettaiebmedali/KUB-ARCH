# TP 12 — Deployments : mettre à jour sans interruption, revenir en arrière

**Durée : 45 minutes, en binôme (changement de rôle à l'étape 4).**
**Objectif :** déployer le Catalogue avec un Deployment, le mettre à jour progressivement en version 2.0.0, consulter l'historique, revenir en arrière, survivre à une image cassée, puis comparer avec la stratégie Recreate.

```bash
cd ~/kit/tp12-deployments
kubectl apply -f .
kubectl rollout status deployment/catalogue
kubectl get deployment,replicaset,pods -l app=catalogue
```

**Résultat attendu :** un Deployment `3/3`, **un** ReplicaSet (nom en `catalogue-<empreinte>`) et trois pods dont le nom reprend celui du ReplicaSet. Trois niveaux : le Deployment gère des ReplicaSets, qui gèrent des pods.

## Étape 1 — Observer le trafic pendant les opérations (5 min)

Dans un **deuxième terminal**, laissez tourner un client qui affiche la version servie :

```bash
kubectl run client --image=busybox:1.37 --restart=Never -- \
  sh -c 'while true; do wget -qO- -T 2 http://catalogue/ || echo ÉCHEC; echo; sleep 0.5; done'
kubectl logs -f client
```

## Étape 2 — La mise à jour progressive (10 min)

Dans le premier terminal :

```bash
kubectl set image deployment/catalogue web=catalogue:2.0.0
kubectl annotate deployment/catalogue kubernetes.io/change-cause="Version 2.0.0 : nouvelle version" --overwrite
kubectl rollout status deployment/catalogue
kubectl get replicasets -l app=catalogue
kubectl rollout history deployment/catalogue
```

**Résultat attendu :** dans le second terminal, les réponses `"version":"1.0.0"` cèdent la place, peu à peu, à `"version":"2.0.0"`. Avec `maxSurge: 1` et `maxUnavailable: 0`, Kubernetes crée un nouveau pod, attend qu'il soit prêt (sonde `/ready`), puis supprime un ancien, et ainsi de suite. Deux ReplicaSets : l'ancien à 0, le nouveau à 3. L'historique compte deux révisions.

Un `ÉCHEC` isolé peut apparaître au moment où un ancien pod s'arrête alors qu'il reçoit encore du trafic : notez-le, le TP 13 montre comment l'éviter.

## Étape 3 — Revenir en arrière (5 min)

```bash
kubectl rollout undo deployment/catalogue
kubectl rollout status deployment/catalogue
kubectl rollout history deployment/catalogue
kubectl get replicasets -l app=catalogue
```

**Résultat attendu :** l'ancien ReplicaSet est simplement remis à 3 pods : le retour arrière est rapide car rien n'est reconstruit. L'historique renumérote : la révision 1 devient la révision 3.

## Étape 4 — Une image cassée (8 min)

Changez de rôle.

```bash
kubectl set image deployment/catalogue web=catalogue:9.9.9
kubectl rollout status deployment/catalogue --timeout=30s
kubectl get pods -l app=catalogue
kubectl rollout undo deployment/catalogue
kubectl rollout status deployment/catalogue
```

**Résultat attendu :** un seul nouveau pod est créé, bloqué en `ErrImagePull` puis `ImagePullBackOff`, et le `rollout status` expire. Les trois anciens pods continuent de servir : grâce à `maxUnavailable: 0`, la panne n'a jamais touché les utilisateurs (vérifiez le second terminal). `undo` supprime le pod défectueux.

## Étape 5 — Passer à l'échelle (4 min)

```bash
kubectl scale deployment catalogue --replicas=5
kubectl get deployment catalogue
kubectl get replicasets -l app=catalogue
```

**Résultat attendu :** cinq pods, dans le même ReplicaSet : passer à l'échelle ne crée pas de nouvelle révision, seul un changement du modèle de pod (`template`) en crée une.

## Étape 6 — La stratégie Recreate (8 min)

```bash
kubectl patch deployment catalogue -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
kubectl set image deployment/catalogue web=catalogue:2.0.0
kubectl get pods -l app=catalogue -w        # Ctrl+C quand les nouveaux pods sont Running
```

**Résultat attendu :** tous les anciens pods s'arrêtent **avant** que les nouveaux démarrent ; le second terminal affiche quelques `ÉCHEC` pendant la bascule. Recreate convient quand deux versions ne doivent jamais tourner en même temps (changement de schéma de base incompatible, par exemple) ; RollingUpdate est la valeur par défaut pour tout le reste.

## Nettoyage (3 min)

```bash
kubectl delete pod client
kubectl delete -f .
```
