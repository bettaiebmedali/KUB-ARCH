# TP 11 — ConfigMaps et Secrets : la configuration hors de l'image

**Durée : 35 minutes, en binôme.**
**Objectif :** fournir au Catalogue sa configuration par une ConfigMap (en variables d'environnement et en fichier), sa clé d'API par un Secret, puis observer ce qui se passe quand la configuration change.

```bash
cd ~/kit/tp11-config
```

## Étape 1 — La ConfigMap et le Secret (8 min)

```bash
cat configmap-catalogue.yaml
kubectl apply -f configmap-catalogue.yaml
kubectl create secret generic catalogue-secrets --from-literal=API_KEY=s3cr3t-tp-k8s-2026
kubectl get configmap catalogue-config -o yaml | head -15
kubectl get secret catalogue-secrets -o jsonpath='{.data.API_KEY}'; echo
kubectl get secret catalogue-secrets -o jsonpath='{.data.API_KEY}' | base64 -d; echo
```

**Résultat attendu :** dans le Secret, la valeur apparaît encodée en base64 (`czNjcjN0LXRwLWs4cy0yMDI2`), et une simple commande la décode. Le base64 n'est **pas** un chiffrement : un Secret se protège par les droits d'accès (RBAC) et, côté cluster, par le chiffrement d'etcd.

## Étape 2 — Le pod configuré (10 min)

```bash
cat pod-config.yaml
kubectl apply -f pod-config.yaml
kubectl port-forward pod/catalogue-config 8081:5000 &
sleep 2
curl -s localhost:8081/config | python3 -m json.tool
kubectl exec catalogue-config -- ls /etc/catalogue
kubectl exec catalogue-config -- cat /etc/catalogue/reglages.properties
```

**Résultat attendu :** `/config` affiche le message `Bonjour depuis une ConfigMap`, le niveau de journal `DEBUG`, `cle_api : définie (18 caractères)` (l'application ne montre jamais la valeur) et le contenu des fichiers montés. Dans `/etc/catalogue`, chaque clé de la ConfigMap est devenue un fichier.

## Étape 3 — Modifier la configuration à chaud (10 min)

```bash
kubectl patch configmap catalogue-config --type merge \
  -p '{"data":{"MESSAGE_ACCUEIL":"Message modifié","reglages.properties":"remise.groupe=15\nseuil.groupe=3\ndevise=EUR\n"}}'
sleep 70
curl -s localhost:8081/config | python3 -m json.tool | grep -E '"message"|remise'
```

**Résultat attendu :** le fichier monté affiche `remise.groupe=15` (le kubelet le met à jour en une minute environ), mais `message` vaut toujours `Bonjour depuis une ConfigMap` : une variable d'environnement est lue au démarrage du conteneur, une fois pour toutes. Pour la prendre en compte :

```bash
kill %1
kubectl delete pod catalogue-config
kubectl apply -f pod-config.yaml
kubectl port-forward pod/catalogue-config 8081:5000 &
sleep 2
curl -s localhost:8081/ | python3 -m json.tool
kill %1
```

## Étape 4 — Les règles de nommage (5 min)

```bash
kubectl create configmap Mauvais-Nom --from-literal=a=1      # refusé : majuscules interdites dans le nom
kubectl create configmap bon-nom --from-literal='cle avec espace=1'   # refusé : espace interdit dans une clé
kubectl create configmap bon-nom --from-literal=cle.valide-1_ok=1     # accepté
kubectl exec catalogue-config -- python -c "import os; print(sorted(k for k in os.environ if k[0] in 'MNr'))"
kubectl delete configmap bon-nom
```

**Résultat attendu :** le nom d'un objet suit la règle DNS (minuscules, chiffres, tirets, points) ; une clé n'accepte que lettres, chiffres, `-`, `_` et `.`. La dernière commande montre que la clé `reglages.properties` a aussi été injectée en variable : depuis Kubernetes 1.32, une validation assouplie, activée par défaut, accepte ces noms de variables. Un shell ne peut pourtant pas lire une variable avec un point : gardez des MAJUSCULES_SOULIGNÉES pour les variables et les noms avec points pour les fichiers.

## Nettoyage (2 min)

```bash
kubectl delete -f pod-config.yaml -f configmap-catalogue.yaml
kubectl delete secret catalogue-secrets
```
