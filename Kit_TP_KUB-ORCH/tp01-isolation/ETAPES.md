# TP 1 — Isolation et couches : ce qu'est vraiment un conteneur

**Durée : 45 minutes, en binôme (pilote et copilote, changement de rôle à l'étape 4).**
**Objectif :** voir de vos yeux les trois mécanismes du noyau Linux qu'utilise Docker : les namespaces qui isolent, les cgroups qui limitent et le système de fichiers en couches avec copie à l'écriture.

## Étape 1 — Préparer l'environnement (10 min)

1. Sur github.com, créez un dépôt **public** nommé `kub-orch`, en cochant « Add a README file ».
2. Bouton **Code** → onglet **Codespaces** → **Create codespace on main**.
3. Glissez `Kit_TP_KUB-ORCH.zip` dans l'explorateur de fichiers du Codespace, puis dans le terminal :

```bash
unzip -q Kit_TP_KUB-ORCH.zip -d ~/kit && rm Kit_TP_KUB-ORCH.zip
ls ~/kit
docker version --format 'Client {{.Client.Version}} / Serveur {{.Server.Version}}'
docker info --format 'cgroups version {{.CgroupVersion}}'
```

**Résultat attendu :** la liste des dossiers du kit (`app`, `tp01-isolation`…), les deux versions de Docker et, en général, `cgroups version 2`.

## Étape 2 — Les namespaces : un conteneur se croit seul (10 min)

```bash
docker run -d --name iso alpine:3.22 sleep 1d
docker exec iso ps            # un seul processus : sleep, avec le PID 1
docker exec iso hostname      # le nom de la machine… c'est l'identifiant du conteneur
ps -ef | grep "sleep 1d"      # vu de l'hôte : le même processus, avec un autre PID
PID=$(docker inspect -f '{{.State.Pid}}' iso); echo $PID
sudo ls -l /proc/$PID/ns      # les namespaces du conteneur : pid, net, mnt, uts, ipc…
sudo readlink /proc/1/ns/pid /proc/$PID/ns/pid   # deux numéros différents
```

**Résultat attendu :** dans le conteneur, `sleep` est le PID 1 ; sur l'hôte, il a un PID ordinaire. Les deux lignes de `readlink` affichent des numéros différents : ce sont deux espaces de processus distincts.

Sans Docker, avec le seul noyau Linux :

```bash
sudo unshare --uts --pid --fork --mount-proc sh -c 'hostname maison; hostname; ps aux'
```

**Résultat attendu :** `maison`, puis une liste de processus qui commence au PID 1. Le nom d'hôte de votre Codespace n'a pas changé (`hostname`) : c'est cela, un namespace.

> Si `/proc/$PID` n'existe pas, votre Docker tourne sur une autre machine que votre terminal : passez à l'étape 3, le reste du TP fonctionne.

## Étape 3 — Les cgroups : un conteneur est limité (10 min)

```bash
docker run -d --name limite --memory 64m --cpus 0.5 alpine:3.22 sleep 1d
docker stats --no-stream limite                      # colonne MEM USAGE / LIMIT : 64MiB
docker inspect -f 'Mémoire={{.HostConfig.Memory}} CPU={{.HostConfig.NanoCpus}}' limite
docker exec limite cat /sys/fs/cgroup/memory.max     # 67108864 octets = 64 Mio
```

Un programme qui dépasse sa limite :

```bash
docker run --name gourmand --memory 32m --memory-swap 32m python:3.12-slim \
  python -c "x = bytearray(100 * 1024 * 1024)"
docker inspect -f 'OOMKilled={{.State.OOMKilled}} Code={{.State.ExitCode}}' gourmand
```

**Résultat attendu :** `OOMKilled=true Code=137`. Le noyau a tué le processus qui demandait 100 Mio dans une boîte de 32 Mio. Le code 137 (128 + 9, le signal KILL) reviendra au jour 2 dans Kubernetes, sous le nom `OOMKilled`.

## Étape 4 — Les couches d'une image (10 min)

Changez de rôle : le copilote prend le clavier.

```bash
docker build --build-arg VERSION=1.0.0 -t catalogue:1.0.0 ~/kit/app
docker history catalogue:1.0.0
docker image inspect -f '{{len .RootFS.Layers}} couches' python:3.12-slim catalogue:1.0.0
```

Modifiez une ligne de code (par exemple le message par défaut dans `~/kit/app/app.py`), puis reconstruisez :

```bash
docker build --build-arg VERSION=1.0.0 -t catalogue:1.0.0 ~/kit/app
```

**Résultat attendu :** `docker history` montre une couche par instruction du Dockerfile. L'image `catalogue` a quelques couches de plus que `python:3.12-slim` : elle les réutilise. À la reconstruction, l'étape `pip install` affiche `CACHED` : seules les couches à partir de `COPY app.py` sont refaites. Annulez ensuite votre modification de `app.py` et reconstruisez une dernière fois.

## Étape 5 — La copie à l'écriture (5 min)

```bash
docker run --name cow alpine:3.22 sh -c 'echo coucou > /etc/message; rm /etc/motd; echo "# modif" >> /etc/profile'
docker diff cow
docker run --rm alpine:3.22 ls /etc/message
```

**Résultat attendu :** `docker diff` liste `A /etc/message` (ajouté), `C /etc/profile` (modifié), `D /etc/motd` (supprimé) et `C /etc`. Le dernier `ls` échoue : l'image n'a pas bougé, seules les modifications du conteneur `cow` ont été écrites dans sa couche propre.

## Nettoyage

```bash
docker rm -f iso limite gourmand cow
```

Gardez l'image `catalogue:1.0.0` : elle sert dans tous les TP suivants.
