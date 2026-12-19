#!/usr/bin/env bash
# Only disposable, single-tenant GitHub-hosted workers. Never use an ambient API.
set -euo pipefail
umask 077
[[ "${GITHUB_ACTIONS:-}" == true && "$RUNNER_ENVIRONMENT" == github-hosted ]]
case "$APP" in headlamp|jellyfin|stirling-pdf|emqx|open-webui|renovate|rustfs|seerr|valkey|victoria-metrics-single|victoria-logs-single|grafana) ;; *) exit 2;; esac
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
import os, sys,json
from pathlib import Path
sys.path.insert(0,"scripts")
from watch import prepare
from compare import fixture
report = prepare(os.environ["APP"],Path(sys.argv[1]),os.environ["MODE"]=="true", os.getenv("BOOTSTRAP")=="true")
(Path(sys.argv[1])/"report").write_text(json.dumps(report))
if report["state"]=="baseline":
    old=Path(sys.argv[1])/"old.tgz"
    old.write_bytes(fixture(old.read_bytes()))
if report.get("proof") != "sha256:" + os.environ["PROOF"]:
    raise SystemExit("candidate changed between discovery and native test")
PY
lock="applications/$APP/chart.lock.json"
while read -r image child;do
  docker buildx imagetools inspect --raw "$image" >"$work/index"
  test "sha256:$(sha256sum "$work/index"|cut -d' ' -f1)" = "${image##*@}"
  test "$(jq -r --arg arch "$ARCH" '.manifests[]|select(.platform.os=="linux" and .platform.architecture==$arch)|.digest' "$work/index")" = "$child"
  echo "Verified $ARCH image $child"
done < <(jq -r --arg arch "$ARCH" '.images[]|[.ref,.platforms[$arch]]|@tsv' "$lock")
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
# Never install a second reconciler. The reviewed scenario and native proof
# must both select the built-in Helm controller.
test "$(jq -r .snapshot.reconciler "applications/$APP/scenario.json")" = k3s
kubectl get crd helmcharts.helm.cattle.io -o name
kubectl get crd -o json | jq -e 'all(.items[]; .spec.group != "helm.toolkit.fluxcd.io" and .spec.group != "source.toolkit.fluxcd.io")' >/dev/null
python3 scripts/tasks.py "$work" init
kind=deployment
case "$APP" in
  emqx) kind=statefulset; claims=(settings);;
  open-webui) kind=statefulset; port=80; path=/health; pattern='true'; claims=(settings);dir=/app/backend/data;;
  renovate) kind=cronjob;claims=();;
  rustfs) claims=(settings logs);;
  seerr) kind=statefulset; port=80;path=/api/v1/settings/public;pattern='initialized';claims=(settings);dir=/app/config;;
  valkey) claims=(settings);;
  grafana) claims=(settings);;
  victoria-metrics-single|victoria-logs-single) kind=statefulset; claims=(settings);;
  headlamp) port=80; path=/; pattern='headlamp'; claims=();;
  jellyfin) port=8096; path=/System/Info/Public; pattern='ServerName'; claims=(settings library); dir=/config;;
  stirling-pdf) port=8080; path=/api/v1/info/status; pattern='UP'; claims=(settings); dir=/configs;;
esac
for claim in "${claims[@]}"; do
  size=2Gi
  if [[ "$APP/$claim" == jellyfin/settings ]]; then size=4Gi; fi
  echo "apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: $claim}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: $size}}" | k create -f -
done
installer=docker.io/rancher/klipper-helm@sha256:e2289066485f0bd74730401d3fbd91f6918c5e5bd100943aa743b6f39dfc3019
deploy(){
  local chart="$1" revision="$2"
  echo "$APP on $ARCH, revision $revision"
  jq -n --arg name "$APP" --arg job "$installer" --rawfile values "$work/values.json" \
    --rawfile chart <(base64 -w0 "$work/$chart.tgz") \
    '{apiVersion:"helm.cattle.io/v1",kind:"HelmChart",metadata:{name:$name,namespace:$name},
      spec:{targetNamespace:$name,chartContent:$chart,valuesContent:$values,driver:"secret",failurePolicy:"abort",jobImage:$job}}' | k apply --server-side --field-manager=marketplace-test -f -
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
  if [[ $kind == cronjob ]];then
    python3 scripts/tasks.py "$work" "$1"
    return
  fi
  k rollout status "$kind" --timeout=360s
  # helm test is opt-in. Fail if a chart test Pod ran during installation.
  k get pods -o json | jq -e 'all(.items[]; .metadata.annotations["helm.sh/hook"] == null)' >/dev/null
  svc=$(k get svc -o jsonpath='{.items[*].metadata.name}')
  pod=$(k get pods -o json | jq -er --slurpfile lock "$lock" '
    [$lock[0].images[].ref] as $pins |
    [.items[]|select(.metadata.deletionTimestamp==null and .status.containerStatuses[0].ready and
     (([.spec.containers[].image,.spec.initContainers[]?.image]|unique)==($pins|unique)))]|select(length==1)|.[0].metadata.name')
  if [[ "$APP" == jellyfin ]]; then
    k get pod "$pod" -o json | jq -e '
      .spec.securityContext.fsGroup == 16542 and
      (.spec.containers[0].securityContext | .runAsNonRoot and .runAsUser == 16542 and
        .runAsGroup == 16542 and .allowPrivilegeEscalation == false and .capabilities.drop == ["ALL"]) and
      any(.spec.containers[0].volumeMounts[]; .mountPath == "/media" and .readOnly == true)
    ' >/dev/null
  fi
  case "$APP" in
    emqx|valkey|rustfs|victoria-metrics-single|victoria-logs-single|grafana)
      python3 scripts/tasks.py "$work" "$1" "$pod"
      return;;
  esac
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
trap 'echo "Failed at line $LINENO";k get pods,events --no-headers 2>/dev/null | tail -12 || true' ERR
deploy old 1
probe seed
deploy new 2
probe verify
if [[ $kind != cronjob ]];then
  k rollout restart "$kind"
fi
probe verify
deploy old 3
probe verify
k delete helmchart.helm.cattle.io "$APP" --timeout=180s
test -z "$(k get deploy,sts,cronjob,svc -o name)"
for claim in "${claims[@]}"; do test "$(k get pvc "$claim" -o jsonpath='{.status.phase}')" = Bound; done
kubectl delete ns "$APP" --timeout=180s
echo "Passed $APP on $ARCH including controller cleanup"
