# TP 2 — Données et réseaux : sans état, avec état, et conteneurs qui se parlent

**Durée : 35 minutes, en binôme.**
**Objectif :** constater qu'un conteneur est jetable, protéger les données avec un volume, puis relier l'application Catalogue à sa base PostgreSQL par un réseau Docker.

## Étape 1 — Un conteneur avec état, sans volume : les données disparaissent (8 min)

```bash
docker run -d --name base -e POSTGRES_PASSWORD=tp postgres:16-alpine
sleep 5
docker exec base psql -U postgres -c "CREATE TABLE note (texte text); INSERT INTO note VALUES ('important');"
docker exec base psql -U postgres -c "SELECT * FROM note;"
docker rm -f base
docker run -d --name base -e POSTGRES_PASSWORD=tp postgres:16-alpine
sleep 5
docker exec base psql -U postgres -c "SELECT * FROM note;"
```

**Résultat attendu :** la dernière commande répond `relation "note" does not exist`. Le conteneur a été remplacé ; ses données vivaient dans sa couche propre et sont parties avec lui.

## Étape 2 — Le même conteneur avec un volume nommé (8 min)

```bash
docker rm -f base
docker volume create donnees-tp
docker run -d --name base -e POSTGRES_PASSWORD=tp -v donnees-tp:/var/lib/postgresql/data postgres:16-alpine
sleep 5
docker exec base psql -U postgres -c "CREATE TABLE note (texte text); INSERT INTO note VALUES ('important');"
docker rm -f base
docker run -d --name base -e POSTGRES_PASSWORD=tp -v donnees-tp:/var/lib/postgresql/data postgres:16-alpine
sleep 5
docker exec base psql -U postgres -c "SELECT * FROM note;"
docker volume inspect donnees-tp --format '{{.Mountpoint}}'
```

**Résultat attendu :** la ligne `important` a survécu au remplacement du conteneur. Le volume est géré par Docker, hors du conteneur.

Deux autres façons de monter des données :

```bash
# Montage d'un dossier de l'hôte (bind mount) : pratique en développement
docker run --rm -v ~/kit/app:/code:ro -w /code alpine:3.22 ls

# Conteneur de données : l'ancien motif, remplacé aujourd'hui par les volumes nommés
docker create -v /partage --name donnees alpine:3.22
docker run --rm --volumes-from donnees alpine:3.22 sh -c 'echo bonjour > /partage/msg'
docker run --rm --volumes-from donnees alpine:3.22 cat /partage/msg
```

## Étape 3 — Les réseaux : se trouver par son nom (10 min)

```bash
docker run -d --name web1 catalogue:1.0.0
docker run --rm alpine:3.22 ping -c1 -W1 web1          # échec : bad address 'web1'

docker network create reseau-tp
docker run -d --name web2 --network reseau-tp catalogue:1.0.0
docker run --rm --network reseau-tp alpine:3.22 wget -qO- http://web2:5000/

docker run -d --name web3 -p 8080:5000 catalogue:1.0.0
curl localhost:8080/

docker run --rm --network host alpine:3.22 ip -brief addr   # les interfaces de l'hôte
docker run --rm --network none alpine:3.22 ip -brief addr   # seulement lo
```

**Résultat attendu :** sur le réseau par défaut, les conteneurs ne se trouvent pas par leur nom. Sur un réseau créé (`reseau-tp`), Docker fournit un DNS interne : `web2` répond. Avec `-p 8080:5000`, l'application est publiée sur un port de l'hôte.

## Étape 4 — L'application et sa base sur le même réseau (9 min)

```bash
docker run -d --name db --network reseau-tp \
  -e POSTGRES_USER=catalogue -e POSTGRES_PASSWORD=catalogue -e POSTGRES_DB=catalogue \
  -v ~/kit/app/db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro \
  postgres:16-alpine
docker run -d --name web --network reseau-tp -p 8081:5000 \
  -e DB_HOST=db -e DB_NAME=catalogue -e DB_USER=catalogue -e DB_PASSWORD=catalogue \
  catalogue:1.0.0
sleep 5
curl -s localhost:8081/ready
curl -s localhost:8081/formations | head -c 300; echo
```

**Résultat attendu :** `/ready` répond `"base": "ok"` et `/formations` indique `"source": "postgresql"` avec quatre formations lues dans la base.

Comptez les options de ces deux commandes : c'est exactement ce que Docker Compose va décrire dans un fichier au TP 3.

## Nettoyage

```bash
docker rm -f base web1 web2 web3 web db
docker rm donnees
docker network rm reseau-tp
docker volume rm donnees-tp
```
