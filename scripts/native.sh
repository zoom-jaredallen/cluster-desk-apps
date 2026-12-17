#!/usr/bin/env bash
# Only disposable, single-tenant GitHub-hosted workers. Never use an ambient API.
set -euo pipefail
umask 077
[[ "${GITHUB_ACTIONS:-}" == true && "$RUNNER_ENVIRONMENT" == github-hosted ]]
case "$APP" in headlamp|jellyfin|stirling-pdf) ;; *) exit 2;; esac
case "$ARCH/$(uname -m)" in amd64/x86_64|arm64/aarch64) ;; *) exit 2;; esac
work=$(mktemp -d)
id=
cleanup() {
  if [[ -n "$id" ]]; then docker rm -fv "$id" >/dev/null || exit 1; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
export KUBECONFIG="$work/config"
unset HELM_KUBECONTEXT HELM_KUBEAPISERVER HELM_KUBETOKEN
python3 - "$work" <<'PY'
import os, sys
from pathlib import Path
sys.path.insert(0,"scripts")
from watch import prepare
from compare import fixture
report = prepare(os.environ["APP"],Path(sys.argv[1]),os.environ["MODE"]=="true", os.getenv("BOOTSTRAP")=="true")
if report["state"]=="baseline":
    old=Path(sys.argv[1])/"old.tgz"
    old.write_bytes(fixture(old.read_bytes()))
if report.get("proof") != "sha256:" + os.environ["PROOF"]:
    raise SystemExit("candidate changed between discovery and native test")
PY
image=$(jq -r '.images[0].ref' "applications/$APP/chart.lock.json")
docker buildx imagetools inspect --raw "$image" >"$work/index"
test "sha256:$(sha256sum "$work/index"|cut -d' ' -f1)" = "${image##*@}"
child=$(jq -r --arg arch "$ARCH" '.images[0].platforms[$arch]' "applications/$APP/chart.lock.json")
test "$(jq -r --arg arch "$ARCH" '.manifests[]|select(.platform.os=="linux" and .platform.architecture==$arch)|.digest' "$work/index")" = "$child"
id=$(docker run -d --privileged --platform "linux/$ARCH" -p 127.0.0.1::6443 \
  rancher/k3s@sha256:fb940fd33b04fe6894e5c09ca1d976e25a5eb378e2ee49144401d660dd1d306f \
  server --disable=traefik,servicelb,metrics-server)
endpoint=$(docker port "$id" 6443/tcp)
[[ "$endpoint" =~ ^127\.0\.0\.1:[0-9]+$ ]]
for i in {1..90}; do
  docker exec "$id" cat /etc/rancher/k3s/k3s.yaml >"$work/raw" 2>/dev/null || { sleep 2; continue; }
  sed "s@127.0.0.1:6443@$endpoint@g" "$work/raw" >"$KUBECONFIG"
  if kubectl get nodes -o name | grep -q node/; then break; fi
  sleep 2
done
kubectl wait node --all --for=condition=Ready --timeout=120s
test "$(kubectl get nodes -o jsonpath='{.items[*].status.nodeInfo.architecture}')" = "$ARCH"
kubectl create ns "$APP"
k(){ kubectl -n "$APP" "$@"; }
case "$APP" in
  headlamp) port=80; path=/; pattern='headlamp'; claims=();;
  jellyfin) port=8096; path=/System/Info/Public; pattern='ServerName'; claims=(settings library); dir=/config;;
  stirling-pdf) port=8080; path=/api/v1/info/status; pattern='UP'; claims=(settings); dir=/configs;;
esac
for claim in "${claims[@]}"; do
  echo "apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: $claim}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 2Gi}}" | k create -f -
done
installer=docker.io/rancher/klipper-helm@sha256:e2289066485f0bd74730401d3fbd91f6918c5e5bd100943aa743b6f39dfc3019
deploy(){
  local chart="$1" revision="$2"
  jq -n --arg name "$APP" --arg job "$installer" --rawfile values "$work/values.json" \
    --arg chart "$(base64 -w0 "$work/$chart.tgz")" \
    '{apiVersion:"helm.cattle.io/v1",kind:"HelmChart",metadata:{name:$name,namespace:$name},
      spec:{targetNamespace:$name,chartContent:$chart,valuesContent:$values,driver:"secret",failurePolicy:"abort",jobImage:$job}}' | k apply -f -
  for i in {1..120}; do
    if helm status "$APP" -n "$APP" -o json 2>/dev/null | jq -e --argjson r "$revision" '.version==$r and .info.status=="deployed"' >/dev/null; then
      return
    fi
    sleep 3
  done
  k get jobs,pod
  exit 1
}
probe(){
  local svc pod
  k rollout status deployment --timeout=240s
  svc=$(k get svc -o jsonpath='{.items[*].metadata.name}')
  pod=$(k get pods -o json | jq -er --arg image "$image" '[.items[]|select(.metadata.deletionTimestamp==null and .spec.containers[0].image==$image and .status.containerStatuses[0].ready)]|select(length==1)|.[0].metadata.name')
  for i in {1..30}; do
    if k get --raw "/api/v1/namespaces/$APP/services/$svc:$port/proxy$path" >"$work/http" && grep -iq "$pattern" "$work/http"; then
      if [[ -n "${dir:-}" ]]; then
        if [[ "$1" == seed ]]; then k exec "$pod" -- sh -c 'echo retained >"$1/.qualification"' sh "$dir"; fi
        test "$(k exec "$pod" -- cat "$dir/.qualification")" = retained
      fi
      return
    fi
    sleep 3
  done
  exit 1
}
deploy old 1
probe seed
deploy new 2
probe verify
k rollout restart deployment
probe verify
deploy old 3
probe verify
k delete helmchart.helm.cattle.io "$APP" --timeout=180s
test -z "$(k get deploy,svc -o name)"
for claim in "${claims[@]}"; do test "$(k get pvc "$claim" -o jsonpath='{.status.phase}')" = Bound; done
kubectl delete ns "$APP" --timeout=180s
echo "Passed $APP on $ARCH including controller cleanup"
