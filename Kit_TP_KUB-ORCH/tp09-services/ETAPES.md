# TP 9 — Découverte de services : une adresse stable devant des pods éphémères

**Durée : 30 minutes, en binôme.**
**Objectif :** placer un Service devant trois pods du Catalogue, le joindre par son nom DNS, observer la répartition de charge et les points de terminaison, puis exposer l'application hors du cluster.

```bash
cd ~/kit/tp09-services
kubectl apply -f pods-catalogue.yaml
kubectl get pods -l app=catalogue -o wide     # trois adresses IP différentes
```

## Étape 1 — Un Service ClusterIP (7 min)

```bash
kubectl apply -f service-catalogue.yaml
kubectl get service catalogue
kubectl describe service catalogue | grep -E "IP:|Port|Endpoints|Selector"
kubectl get endpointslices -l kubernetes.io/service-name=catalogue
```

**Résultat attendu :** le Service reçoit une adresse virtuelle fixe (`CLUSTER-IP`, en 10.96.x.x). Les EndpointSlices listent les trois adresses des pods sélectionnés par `app=catalogue,tier=web`, sur le port 5000.

## Étape 2 — Le DNS et la répartition de charge (8 min)

```bash
kubectl run -it --rm client --image=busybox:1.37 --restart=Never -- sh -c '
  nslookup catalogue.formation.svc.cluster.local
  for i in 1 2 3 4 5 6; do wget -qO- http://catalogue/; echo; done
  cat /etc/resolv.conf'
```

**Résultat attendu :** le nom complet `catalogue.formation.svc.cluster.local` se résout en l'adresse du Service. Le nom court `catalogue` suffit dans le même espace de noms, grâce à la ligne `search` de `/etc/resolv.conf`. Le champ `pod` des réponses varie : les requêtes sont réparties entre les trois pods.

## Étape 3 — Le Service suit les labels, pas les pods (7 min)

```bash
kubectl label pod catalogue-2 tier=maintenance --overwrite
kubectl get endpointslices -l kubernetes.io/service-name=catalogue
kubectl delete pod catalogue-3
kubectl get endpointslices -l kubernetes.io/service-name=catalogue
kubectl apply -f pods-catalogue.yaml
kubectl get pods -l app=catalogue -L tier
```

**Résultat attendu :** dès que `catalogue-2` change de label, il sort du Service (il tourne toujours, mais ne reçoit plus de trafic : pratique pour isoler un pod à examiner). Le pod supprimé disparaît aussi des points de terminaison. Après le nouvel `apply`, `catalogue-3` est recréé et `catalogue-2` reprend le label `tier=web` : le Service a de nouveau trois points de terminaison.

## Étape 4 — Exposer hors du cluster : NodePort (6 min)

```bash
kubectl apply -f service-externe.yaml
kubectl get service catalogue-externe          # PORT(S) 80:30080/TCP
minikube ip
curl -s http://$(minikube ip):30080/; echo
minikube service catalogue-externe -n formation --url
```

**Résultat attendu :** l'application répond sur le port 30080 de l'adresse du nœud Minikube. Dans un cloud (GKE, par exemple), un Service de type `LoadBalancer` irait plus loin : il commanderait un répartiteur de charge avec une adresse publique.

## Pour aller plus loin — kube-proxy sous le capot (2 min)

```bash
kubectl -n kube-system get daemonset kube-proxy
minikube ssh -- sudo iptables -t nat -L KUBE-SERVICES -n | grep catalogue
```

kube-proxy, présent sur chaque nœud, traduit chaque Service en règles réseau du noyau : c'est lui qui redirige l'adresse virtuelle vers un pod.

## Nettoyage

```bash
kubectl delete -f .
```
