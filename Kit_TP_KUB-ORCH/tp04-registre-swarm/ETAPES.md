# TP 4 — Registre d'images et premier orchestrateur : Docker Swarm

**Durée : 35 minutes, en binôme.**
**Objectif :** publier l'image du Catalogue dans un registre, puis confier son exécution à un orchestrateur (Docker Swarm, intégré à Docker) : répliques, autoréparation, passage à l'échelle et mise à jour progressive. Demain, nous ferons la même chose avec Kubernetes.

## Étape 1 — Un registre privé local (10 min)

```bash
docker run -d --name registre -p 5005:5000 registry:3
docker tag catalogue:1.0.0 localhost:5005/catalogue:1.0.0
docker push localhost:5005/catalogue:1.0.0
curl -s localhost:5005/v2/_catalog; echo
curl -s localhost:5005/v2/catalogue/tags/list; echo
docker image inspect -f '{{index .RepoDigests 0}}' localhost:5005/catalogue:1.0.0
```

**Résultat attendu :** `{"repositories":["catalogue"]}` puis `{"name":"catalogue","tags":["1.0.0"]}`. Le *digest* (`sha256:…`) identifie le contenu exact de l'image : une étiquette peut être déplacée, un digest jamais.

Supprimez la copie locale et récupérez-la depuis le registre :

```bash
docker rmi localhost:5005/catalogue:1.0.0
docker pull localhost:5005/catalogue:1.0.0
```

## Étape 2 — Créer un cluster Swarm et un service (8 min)

Préparez d'abord une version 2.0.0 de l'image (elle servira à l'étape 4) :

```bash
docker build --build-arg VERSION=2.0.0 -t catalogue:2.0.0 ~/kit/app
docker swarm init
docker node ls
docker service create --name catalogue --replicas 3 -p 8088:5000 catalogue:1.0.0
docker service ls
docker service ps catalogue
for i in 1 2 3 4; do curl -s localhost:8088/; echo; done
```

**Résultat attendu :** un nœud `Leader`, un service `3/3`. Les appels sur le port unique 8088 sont répartis entre les répliques : le champ `pod` change. Docker signale que l'image n'est pas dans un registre : sans gravité sur un cluster d'un seul nœud.

> Si le port 8088 ne répond pas, votre environnement bloque le réseau de routage de Swarm. Vérifiez le service avec `docker service ps catalogue` et `docker service logs catalogue` : le reste du TP fonctionne.

## Étape 3 — Autoréparation et passage à l'échelle (7 min)

```bash
docker rm -f $(docker ps -q -f name=catalogue.2)
sleep 8
docker service ps catalogue
docker service scale catalogue=5
docker service ls
```

**Résultat attendu :** la tâche `catalogue.2` apparaît deux fois : l'ancienne en `Failed` ou `Shutdown`, la nouvelle en `Running`. Vous n'avez rien relancé : l'orchestrateur compare en permanence l'état réel à l'état demandé (3 répliques) et corrige l'écart. Après `scale`, le service affiche `5/5`.

## Étape 4 — Mise à jour progressive et retour arrière (7 min)

```bash
docker service update --image catalogue:2.0.0 --update-parallelism 1 --update-delay 3s catalogue
docker service ps catalogue --filter desired-state=running
curl -s localhost:8088/; echo
docker service rollback catalogue
docker service inspect catalogue --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}'
```

**Résultat attendu :** les répliques passent une à une en 2.0.0 (champ `version`), puis `rollback` revient à `catalogue:1.0.0`.

## Nettoyage (3 min)

```bash
docker service rm catalogue
docker swarm leave --force
docker rm -f registre
```

Gardez les images `catalogue:1.0.0` et `catalogue:2.0.0` : elles serviront demain dans Kubernetes.
