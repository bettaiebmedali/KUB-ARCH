# TP 3 — Docker Compose : une infrastructure de trois conteneurs dans un fichier

**Durée : 55 minutes, en binôme (changement de rôle à l'étape 4).**
**Objectif :** décrire le Catalogue, sa base PostgreSQL et son cache Redis dans `compose.yaml`, démarrer l'ensemble en une commande, observer le cache, puis passer l'application à trois répliques.

## Étape 1 — Lire le fichier (8 min)

```bash
cd ~/kit/tp03-compose
cat compose.yaml
docker compose config --services
```

Repérez avec votre binôme : les trois services (`web`, `db`, `cache`), le volume `donnees`, la condition `service_healthy` et la plage de ports `5000-5002`.

**Résultat attendu :** `docker compose config --services` affiche `db`, `cache` et `web` (l'ordre peut varier).

## Étape 2 — Démarrer l'infrastructure (10 min)

```bash
docker compose up -d --build
docker compose ps
docker compose logs db --tail 5
```

**Résultat attendu :** trois conteneurs `Up` ; `db` passe à `(healthy)` avant que `web` démarre. Le réseau `tp03-compose_default` a été créé sans que vous l'ayez demandé.

## Étape 3 — L'application, sa base et son cache (12 min)

```bash
curl -s localhost:5000/ready; echo
curl -s localhost:5000/formations | python3 -m json.tool | head -8
curl -s localhost:5000/formations | python3 -m json.tool | head -8
sleep 31
curl -s localhost:5000/formations | python3 -m json.tool | head -3
```

**Résultat attendu :** `/ready` indique `"base": "ok"` et `"cache": "ok"`. Le premier appel à `/formations` affiche `"cache": "MISS"` et `"source": "postgresql"` (la liste vient de la base) ; le deuxième `"cache": "HIT"` (elle vient de Redis). Après 30 secondes, l'entrée expire : de nouveau `MISS`.

## Étape 4 — Trois répliques de l'application (12 min)

Changez de rôle.

```bash
docker compose up -d --scale web=3
docker compose ps web
for p in 5000 5001 5002; do curl -s localhost:$p/visites; echo; done
for p in 5000 5001 5002; do curl -s localhost:$p/visites; echo; done
```

**Résultat attendu :** trois conteneurs `web`, publiés sur les ports 5000, 5001 et 5002. Le champ `pod` change d'un port à l'autre, mais le compteur `visites` continue de monter : il est stocké dans Redis (`"stockage": "redis"`), partagé par les trois répliques. C'est cela, une application sans état.

Notez ce qui manque : pas de répartition de charge sur un port unique, pas de redémarrage sur une autre machine si celle-ci tombe. C'est le rôle d'un orchestrateur.

## Étape 5 — Persistance et arrêt (8 min)

```bash
docker compose exec db psql -U catalogue -c "SELECT count(*) FROM formation;"
docker compose down
docker volume ls | grep donnees
docker compose up -d
docker compose exec db psql -U catalogue -c "SELECT count(*) FROM formation;"
```

**Résultat attendu :** `docker compose down` supprime les conteneurs et le réseau, mais garde le volume : après le redémarrage, la table contient toujours 4 lignes.

## Nettoyage (5 min)

```bash
docker compose down -v      # -v supprime aussi le volume : les données sont effacées
cd ~
```

## Pour aller plus loin

- `docker compose top` : les processus de chaque service.
- Arrêtez Redis (`docker compose stop cache`) et appelez `/ready` puis `/formations` : l'application reste prête, le cache est signalé `indisponible`.
