# Sourced only after native.sh has created and verified its disposable cluster.
flux_setup(){
  local sum
  case "$ARCH" in
    amd64) sum=c2c397a52930f52d2005c01d276116b059d062de379386d58e98115380a766a2;;
    arm64) sum=dcab945f8d8658662fa1db93e150a602ba1f91da367a82e099bd65595fc7c62c;;
  esac
  curl -fsSL --retry 2 --proto '=https' "https://github.com/fluxcd/flux2/releases/download/v2.9.4/flux_2.9.4_linux_$ARCH.tar.gz" -o "$work/flux.tar.gz"
  echo "$sum  $work/flux.tar.gz" | sha256sum -c -
  tar -xzf "$work/flux.tar.gz" -C "$work" flux
  "$work/flux" install --export --components=source-controller,helm-controller --network-policy=false |
    sed -e 's|image: ghcr.io/fluxcd/source-controller:v1.9.4$|image: ghcr.io/fluxcd/source-controller@sha256:8a8ed0a57b8b86f561d5a4309a69f65e62f0cebe4de8801593c5ff35a3bc3c23|' \
        -e 's|image: ghcr.io/fluxcd/helm-controller:v1.6.3$|image: ghcr.io/fluxcd/helm-controller@sha256:16ada99456385100698a5d7adf90aba8a2089d987ab541c9566b6d7b0e897038|' >"$work/controllers.yaml"
  test "$(grep -c 'image: ghcr.io/fluxcd/.*@sha256:' "$work/controllers.yaml")" = 2
  kubectl apply --server-side -f "$work/controllers.yaml"
  kubectl -n flux-system rollout status deployment --timeout=240s
  k create serviceaccount installer
  k patch serviceaccount installer -p '{"automountServiceAccountToken":false}'
  k create role installer --verb=get,list,watch,create,update,patch,delete --resource=secrets,services,serviceaccounts,statefulsets.apps
  k create role observer --verb=get,list,watch --resource=pods,events,persistentvolumeclaims
  for role in installer observer;do k create rolebinding "$role" --role="$role" --serviceaccount=seerr:installer;done
}
flux_deploy(){
  local pin
  pin=$(jq -er --arg action "$1" 'if $action=="old" then .previousManifest else .manifest end' "$work/report")
  [[ $pin =~ ^sha256:[a-f0-9]{64}$ ]]
  cat <<YAML | k apply -f -
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata: {name: verified}
spec:
  interval: 1h
  url: oci://ghcr.io/seerr-team/seerr/seerr-chart
  ref: {digest: $pin}
  layerSelector: {mediaType: application/vnd.cncf.helm.chart.content.v1.tar+gzip, operation: copy}
YAML
  "$work/flux" reconcile source oci verified -n seerr --timeout=180s
  k get ocirepository verified -o json | jq -e --arg pin "$pin" '.status.artifact.revision|endswith($pin)'
  if [[ $2 == 1 ]];then
    jq -n --slurpfile values "$work/values.json" '{
      apiVersion:"helm.toolkit.fluxcd.io/v2",kind:"HelmRelease",metadata:{name:"seerr"},
      spec:{releaseName:"seerr",interval:"15m",targetNamespace:"seerr",storageNamespace:"seerr",serviceAccountName:"installer",
      chartRef:{kind:"OCIRepository",name:"verified"},values:$values[0],
      install:{crds:"Skip",disableHooks:true,createNamespace:false},test:{enable:false},upgrade:{crds:"Skip",disableHooks:true}}}' | k create -f -
    k wait helmrelease/seerr --for=condition=ready --timeout=360s
  elif [[ $(jq -r .previousManifest "$work/report") == "$pin" && $(jq -r .manifest "$work/report") == "$pin" ]];then
    # Reinstall from the same immutable OCI digest on a baseline exercise.
    "$work/flux" reconcile helmrelease seerr -n seerr --force --timeout=360s
  fi
}
