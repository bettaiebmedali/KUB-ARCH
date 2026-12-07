# TP 5 — Installer Kubernetes en local et faire ses premiers pas

**Durée : 65 minutes, en binôme (changement de rôle à l'étape 5).**
**Objectif :** installer `kubectl` et Minikube dans le Codespace, démarrer un cluster, l'explorer avec l'interface Headlamp, la ligne de commande et l'API, vérifier le DNS interne, puis lancer un premier conteneur.

> Conseil : pour les jours 2 et 3, un Codespace de 4 cœurs est plus confortable (bouton **Code** → **Codespaces** → **…** → **Change machine type**). Celui de 2 cœurs suffit ; il consomme deux fois moins de quota.

## Étape 1 — Installer kubectl et Minikube (12 min)

Le Codespace peut déjà contenir des versions de ces outils ; on installe des versions connues, comme on le ferait sur un serveur.

```bash
# kubectl : le binaire, puis sa somme de contrôle
K=https://dl.k8s.io/release/v1.37.2/bin/linux/amd64
curl -LO $K/kubectl
curl -LO $K/kubectl.sha256
echo "$(cat kubectl.sha256)  kubectl" | sha256sum --check
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
rm kubectl kubectl.sha256

# Minikube
M=https://github.com/kubernetes/minikube/releases/download/v1.39.0
curl -LO $M/minikube-linux-amd64
sudo install -o root -g root -m 0755 minikube-linux-amd64 /usr/local/bin/minikube
rm minikube-linux-amd64

hash -r
kubectl version --client
minikube version
```

**Résultat attendu :** `kubectl: OK` pour la somme de contrôle, puis `Client Version: v1.37.2` et `minikube version: v1.39.0`.

> En cas de difficulté, le script du kit fait la même chose : `bash ~/kit/tp05-minikube/installer-outils.sh`.

## Étape 2 — Démarrer le cluster (10 min)

```bash
minikube start --driver=docker
kubectl get nodes -o wide
kubectl cluster-info
kubectl get pods -A
```

**Résultat attendu :** un nœud `minikube` à l'état `Ready`, en version v1.37.x. Dans l'espace de noms `kube-system` : etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kube-proxy, coredns et storage-provisioner. Ce sont les composants vus en théorie, en chair et en os.

Le premier démarrage télécharge l'image du nœud : comptez quelques minutes.

## Étape 3 — Le tableau de bord Headlamp et les métriques (10 min)

```bash
minikube addons enable metrics-server
minikube addons enable headlamp
kubectl -n headlamp wait --for=condition=Ready pods --all --timeout=180s
kubectl create token headlamp -n headlamp --duration 24h    # copiez le jeton
kubectl port-forward -n headlamp service/headlamp 8080:80
```

Dans l'onglet **Ports** du Codespace, ouvrez le port 8080 dans le navigateur, collez le jeton. Parcourez **Cluster → Nodes**, puis **Workloads → Pods** avec l'espace de noms `kube-system`. Revenez au terminal et arrêtez le transfert de port avec Ctrl+C.

**Résultat attendu :** l'interface Headlamp affiche le nœud et les pods système. L'ancien tableau de bord officiel (Kubernetes Dashboard) a été archivé en janvier 2026 ; Headlamp est l'interface recommandée.

## Étape 4 — La ligne de commande et l'API (10 min)

```bash
kubectl config get-contexts
kubectl api-resources | head -15
kubectl explain pod.spec.containers.image
kubectl get --raw /version

kubectl proxy --port=8001 &
curl -s localhost:8001/api/v1/namespaces/kube-system/pods | grep '"name": "kube-' | head -5
kill %1
```

**Résultat attendu :** le contexte `minikube` est marqué `*`. `kubectl` n'est qu'un client de l'API REST : `kubectl proxy` ouvre un accès local authentifié à cette même API, que `curl` interroge directement en JSON.

## Étape 5 — Le premier conteneur et le DNS du cluster (15 min)

Changez de rôle. Si les images de la veille ont disparu, reconstruisez-les :
`docker build --build-arg VERSION=1.0.0 -t catalogue:1.0.0 ~/kit/app` (même chose avec 2.0.0).

```bash
minikube image load catalogue:1.0.0
minikube image load catalogue:2.0.0
minikube image ls | grep catalogue

kubectl run premier --image=catalogue:1.0.0 --port=5000
kubectl get pods -o wide -w        # Ctrl+C quand le pod est Running
kubectl logs premier

kubectl proxy --port=8001 &
curl -s localhost:8001/api/v1/namespaces/default/pods/premier/proxy/; echo
kill %1

kubectl expose pod premier --port=80 --target-port=5000
kubectl run -it --rm dns --image=busybox:1.37 --restart=Never -- \
  sh -c 'nslookup premier.default.svc.cluster.local; wget -qO- http://premier/'
```

**Résultat attendu :** le pod `premier` passe de `ContainerCreating` à `Running` et reçoit une adresse IP du cluster. Le serveur DNS du cluster (`10.96.0.10`) résout `premier.default.svc.cluster.local`, et `wget` obtient la réponse JSON de l'application par son simple nom, `premier`.

> `minikube image load` copie l'image de votre Docker vers le nœud Minikube, qui a son propre moteur de conteneurs. Sans cette étape, Kubernetes chercherait l'image sur Docker Hub et échouerait.

## Nettoyage (3 min)

```bash
kubectl delete pod premier
kubectl delete service premier
```

Gardez le cluster Minikube : il sert jusqu'à la fin de la formation. En fin de journée, `minikube stop` ; le lendemain matin, `minikube start`.
