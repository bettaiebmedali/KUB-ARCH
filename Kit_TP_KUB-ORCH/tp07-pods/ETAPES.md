# TP 7 — Les pods : manifestes, accès, sondes de santé et volumes

**Durée : 40 minutes, en binôme (changement de rôle à l'étape 4).**
**Objectif :** déployer le Catalogue dans un pod décrit par un manifeste, y accéder (port-forward, logs, exec, cp), voir Kubernetes redémarrer un conteneur malade, puis partager et conserver des données avec des volumes.

Toutes les commandes partent de `cd ~/kit/tp07-pods`, dans l'espace de noms `formation`.

## Étape 1 — Un pod décrit par un manifeste (6 min)

```bash
cd ~/kit/tp07-pods
cat pod-catalogue.yaml
kubectl apply -f pod-catalogue.yaml
kubectl get pod catalogue -o wide
kubectl describe pod catalogue | grep -E "Image:|Limits|Requests|cpu|memory|QoS"
```

**Résultat attendu :** le pod est `Running`. `describe` montre les demandes (`requests` : 100m de CPU et 64 Mi) et les limites (`limits` : 500m et 128 Mi), et la classe de qualité de service `Burstable`.

## Étape 2 — Accéder au pod (10 min)

```bash
kubectl port-forward pod/catalogue 8080:5000 &
sleep 2
curl -s localhost:8080/; echo
curl -s localhost:8080/formations | head -c 200; echo
kubectl logs catalogue --tail 3
kubectl exec catalogue -- whoami
kubectl exec -it catalogue -- sh -c 'hostname; env | grep MESSAGE'
kubectl cp catalogue:/app/catalogue.py ./copie-catalogue.py
head -5 copie-catalogue.py
kill %1
```

**Résultat attendu :** le message `Bonjour depuis un pod Kubernetes`, des journaux JSON (une ligne par requête), l'utilisateur `appli`, puis une copie locale du fichier `catalogue.py` extrait du conteneur. Sans base configurée, `/formations` lit sa liste en mémoire (`"source": "memoire"`).

> `kubectl cp` s'appuie sur la commande `tar` du conteneur ; elle est présente dans l'image du Catalogue.

## Étape 3 — Les sondes : Kubernetes soigne le conteneur (10 min)

```bash
kubectl apply -f pod-sondes.yaml
kubectl get pod catalogue-sondes -w       # Ctrl+C quand READY vaut 1/1
kubectl port-forward pod/catalogue-sondes 8081:5000 &
sleep 2; curl -s localhost:8081/simuler-panne; echo; kill %1
kubectl get pod catalogue-sondes -w       # observez RESTARTS passer à 1 (environ 15 s)
kubectl describe pod catalogue-sondes | grep -A10 Events
```

**Résultat attendu :** après `/simuler-panne`, `/health` répond 500. Au troisième échec consécutif de la sonde de vivacité (3 × 5 s), le kubelet tue le conteneur et le recrée : `RESTARTS` passe à 1. Les événements affichent `Liveness probe failed: HTTP probe failed with statuscode: 500` puis `Killing`. Le nouveau conteneur repart sain : le fichier de panne était dans l'ancien.

## Étape 4 — Un volume partagé entre deux conteneurs (6 min)

Changez de rôle.

```bash
kubectl apply -f pod-partage.yaml
kubectl get pod partage                    # READY 2/2 : deux conteneurs dans le pod
kubectl logs partage -c lecteur --tail 3
kubectl exec partage -c ecrivain -- ls /donnees
```

**Résultat attendu :** le conteneur `lecteur` affiche les dates écrites par le conteneur `ecrivain` : les deux partagent le volume `emptyDir` nommé `commun`. Ce volume vit aussi longtemps que le pod, pas plus.

## Étape 5 — Un volume persistant qui survit au pod (8 min)

```bash
kubectl apply -f pvc-donnees.yaml
kubectl get pvc donnees                    # STATUS Bound
kubectl apply -f pod-persistant.yaml
kubectl exec persistant -- cat /donnees/historique.txt
kubectl delete pod persistant
kubectl apply -f pod-persistant.yaml
kubectl exec persistant -- cat /donnees/historique.txt
kubectl get pv
```

**Résultat attendu :** après la suppression et la recréation du pod, le fichier contient **deux** lignes : les données sont dans le volume persistant, pas dans le conteneur. Minikube a créé automatiquement le volume (`kubectl get pv`) grâce à sa classe de stockage par défaut, `standard`.

## Nettoyage

```bash
kubectl delete -f .
rm -f copie-catalogue.py
```

`kubectl delete -f .` supprime tous les objets décrits par les fichiers du dossier, y compris la réclamation `donnees` et donc ses données.
