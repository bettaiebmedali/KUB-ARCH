# Kit de travaux pratiques — « Kubernetes : orchestrer ses conteneurs » (KUB-ORCH)

Ce kit accompagne les trois journées de formation. Il contient l'application fil rouge **Catalogue** (une petite API web Python / Flask d'un organisme de formation, avec une base PostgreSQL et un cache Redis), les manifestes Kubernetes de chaque TP et, dans chaque dossier, une fiche `ETAPES.md` : les commandes à taper et le résultat attendu à chaque étape.

Les participants décompressent le kit une seule fois, au TP 1, dans `~/kit` :

```bash
unzip -q Kit_TP_KUB-ORCH.zip -d ~/kit && rm Kit_TP_KUB-ORCH.zip
```

## Prérequis

- Un compte GitHub personnel (les comptes d'entreprise bloquent parfois GitHub Codespaces).
- GitHub Codespaces avec la configuration par défaut : Docker est déjà installé, rien n'est à installer sur le poste. La machine de 2 cœurs suffit ; celle de 4 cœurs est plus confortable aux jours 2 et 3 et consomme le quota deux fois plus vite.
- Accès Internet depuis le Codespace vers Docker Hub, dl.k8s.io et github.com (images et téléchargement de kubectl et Minikube).
- Pensez à arrêter ou supprimer le Codespace après la formation (github.com/codespaces).

## Contenu

| Dossier | Jour | Contenu |
|---|---|---|
| `app/` | 1 à 3 | Application Catalogue : `app.py`, `catalogue.py`, 14 tests (`pytest`), `Dockerfile` (python:3.12-slim, utilisateur non root, HEALTHCHECK, gunicorn), `db/init.sql` |
| `tp01-isolation/` | 1 | Namespaces, cgroups, couches et copie à l'écriture |
| `tp02-donnees-reseaux/` | 1 | Volumes, conteneur de données, réseaux Docker |
| `tp03-compose/` | 1 | `compose.yaml` : Catalogue + PostgreSQL 16 + Redis 8, passage à 3 répliques |
| `tp04-registre-swarm/` | 1 | Registre local (`registry:3`) et Docker Swarm |
| `tp05-minikube/` | 2 | Installation de kubectl et Minikube, `installer-outils.sh` en secours, Headlamp, API, DNS, premier pod |
| `demo-gke/` | 2 | Démonstration GKE (Autopilot) à refaire en autonomie, avec un compte Google Cloud |
| `tp06-kubectl/` | 2 | Espaces de noms, contextes, CRUD, dépannage |
| `tp07-pods/` | 2 | Manifestes de pods, port-forward, logs, exec, cp, sondes, emptyDir, volume persistant |
| `tp08-labels/` | 2 | Labels, sélecteurs, annotations |
| `defi-depannage/` | 2 | Cinq pods cassés et la fiche du défi (les solutions sont livrées à part, à la formatrice) |
| `tp09-services/` | 3 | Services ClusterIP et NodePort, DNS, EndpointSlices |
| `tp10-replicasets/` | 3 | ReplicaSet et autoscaler horizontal (HPA) |
| `tp11-config/` | 3 | ConfigMap (variables et fichiers), Secret |
| `tp12-deployments/` | 3 | Deployment : RollingUpdate, historique, retour arrière, Recreate |
| `tp13-projet/` | 3 | Projet final en espace de noms `catalogue-prod` : web (Deployment), PostgreSQL (StatefulSet), Redis, configuration, NodePort 30090 |

## Versions

| Composant | Version |
|---|---|
| kubectl | v1.37.2 |
| Minikube | v1.39.0 (Kubernetes v1.37.0 par défaut, pilote `docker`) |
| Modules complémentaires Minikube | `metrics-server`, `headlamp` |
| Images | `python:3.12-slim`, `postgres:16-alpine`, `redis:8-alpine`, `busybox:1.37`, `alpine:3.22`, `registry:3` |
| Application | Catalogue 1.0.0 et 2.0.0 (même code, version passée à la construction) |

Redis 8 est distribué sous un choix de trois licences, dont l'AGPLv3 ; Valkey, sa reprise sous licence BSD portée par la Linux Foundation, se substitue à `redis:8-alpine` sans changer les manifestes (image `valkey/valkey`).

## Ce qui a été testé, et comment

Tous les manifestes ont été validés contre le schéma de Kubernetes 1.36 (`kubernetes-validate --strict`) et exécutés sur un cluster Kubernetes **1.37.2** à un nœud (containerd), avec les vraies commandes `kubectl` 1.37.2 :

- TP 3 : Compose complet (cache MISS puis HIT, trois répliques avec compteur partagé, persistance du volume) ;
- TP 4 : Swarm (création, autoréparation, passage à l'échelle, mise à jour et retour arrière) ;
- TP 5 à TP 13 et le défi : toutes les étapes, y compris le redémarrage par la sonde de vivacité, la persistance du volume, les sélecteurs, les cinq pannes du défi, le DNS et la répartition de charge des Services, l'autoréparation et l'adoption par le ReplicaSet, la mise à jour à chaud des fichiers de ConfigMap, le déploiement progressif, l'image cassée, Recreate, et le projet final (persistance de PostgreSQL, mise à jour sous trafic : 160 réponses 200 sur 160 avec `preStop`, contre 5 échecs sur 120 sans) ;
- TP 1 et TP 2 : namespaces (`unshare`), limites cgroups, arrêt `OOMKilled` (code 137), `docker diff`, volumes, réseaux et DNS de Docker.

Non exécuté dans l'environnement de préparation, à vérifier une fois dans votre Codespace avant la session : Minikube lui-même et ses modules (Headlamp, metrics-server), donc la montée en charge réelle du HPA ; le réseau de routage de Swarm (port publié 8088) ; le registre `registry:3` ; `kubectl logs --previous` ; la démonstration GKE. Les images de PostgreSQL, Redis et BusyBox utilisées pour les tests étaient des reconstructions locales équivalentes.

**Recommandation : déroulez chaque TP une fois dans un Codespace neuf la veille de la session.**
