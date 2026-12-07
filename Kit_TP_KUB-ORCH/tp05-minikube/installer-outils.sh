#!/usr/bin/env bash
# TP 5 : installe kubectl et minikube (Linux, x86_64 ou arm64), avec des versions fixées.
# Usage : bash ~/kit/tp05-minikube/installer-outils.sh
# Pour changer de version : KUBECTL_VERSION=v1.37.2 MINIKUBE_VERSION=v1.39.0 bash installer-outils.sh
set -euo pipefail

KUBECTL_VERSION="${KUBECTL_VERSION:-v1.37.2}"
MINIKUBE_VERSION="${MINIKUBE_VERSION:-v1.39.0}"

case "$(uname -m)" in
  x86_64) ARCH=amd64 ;;
  aarch64|arm64) ARCH=arm64 ;;
  *) echo "Architecture non prise en charge : $(uname -m)" >&2; exit 1 ;;
esac

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$TMP"

echo "== kubectl ${KUBECTL_VERSION} (${ARCH})"
curl -fsSLO "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/${ARCH}/kubectl"
curl -fsSLO "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/${ARCH}/kubectl.sha256"
echo "$(cat kubectl.sha256)  kubectl" | sha256sum --check
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

echo "== minikube ${MINIKUBE_VERSION} (${ARCH})"
curl -fsSLo minikube "https://github.com/kubernetes/minikube/releases/download/${MINIKUBE_VERSION}/minikube-linux-${ARCH}"
sudo install -o root -g root -m 0755 minikube /usr/local/bin/minikube

echo "== Vérification"
hash -r
kubectl version --client
minikube version
