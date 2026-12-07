# Démonstration — Kubernetes dans le cloud public : Google Kubernetes Engine (GKE)

Cette démonstration est présentée dans les slides du jour 2 ; elle n'est **pas** réalisée en TP, car elle demande un compte Google Cloud avec facturation activée. Les commandes ci-dessous permettent de la refaire en autonomie. Vérifiez les tarifs en vigueur avant de commencer, et supprimez le cluster à la fin.

## 1. Préparer le projet

```bash
gcloud auth login
gcloud config set project MON-PROJET          # remplacez par l'identifiant de votre projet
gcloud services enable container.googleapis.com artifactregistry.googleapis.com
gcloud components install gke-gcloud-auth-plugin
```

## 2. Créer un cluster Autopilot

En mode Autopilot, Google gère les nœuds : vous ne déclarez que vos pods, facturés selon les ressources qu'ils demandent.

```bash
gcloud container clusters create-auto catalogue --region=europe-west9
gcloud container clusters get-credentials catalogue --region=europe-west9
kubectl config get-contexts
kubectl get nodes
```

`get-credentials` ajoute un contexte à `~/.kube/config` : les mêmes commandes `kubectl` que sur Minikube s'appliquent désormais au cluster GKE.

## 3. Publier l'image dans Artifact Registry

```bash
gcloud artifacts repositories create catalogue --repository-format=docker --location=europe-west9
gcloud auth configure-docker europe-west9-docker.pkg.dev
docker tag catalogue:1.0.0 europe-west9-docker.pkg.dev/MON-PROJET/catalogue/catalogue:1.0.0
docker push europe-west9-docker.pkg.dev/MON-PROJET/catalogue/catalogue:1.0.0
```

## 4. Déployer et exposer avec un répartiteur de charge

```bash
kubectl create deployment catalogue --image=europe-west9-docker.pkg.dev/MON-PROJET/catalogue/catalogue:1.0.0 --replicas=3
kubectl expose deployment catalogue --type=LoadBalancer --port=80 --target-port=5000
kubectl get service catalogue -w            # attendez l'adresse EXTERNAL-IP, puis Ctrl+C
curl http://ADRESSE-EXTERNE/
```

Le type `LoadBalancer` fait créer par Google un répartiteur de charge réseau avec une adresse publique.

## 5. Tout supprimer

```bash
kubectl delete service catalogue             # libère le répartiteur de charge
gcloud container clusters delete catalogue --region=europe-west9
gcloud artifacts repositories delete catalogue --location=europe-west9
```
