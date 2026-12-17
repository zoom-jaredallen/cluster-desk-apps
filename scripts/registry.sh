#!/usr/bin/env bash
set -euo pipefail
cd "$RUNNER_TEMP"
image=ghcr.io/zoom-jaredallen/cluster-desk-apps
type=application/vnd.clusterdesk.preview.v1+json
if [[ $1 == pull ]]; then
  if oras manifest fetch "$image:preview" > manifest.json 2>failure; then
    [[ "$BOOTSTRAP" != true ]]
    pin=$(jq -er --arg type "$type" 'select(.layers|length==1)|.layers[0]|select(.mediaType==$type and .size<=33554432)|.digest' manifest.json)
    [[ $pin =~ ^sha256:[a-f0-9]{64}$ ]]
    oras blob fetch "$image@$pin" --output previous.json
    echo "${pin#sha256:}  previous.json" | sha256sum -c -
  else
    cat failure >&2
    [[ "$BOOTSTRAP" == true ]] && grep -Eiq 'not found|404|MANIFEST_UNKNOWN|NAME_UNKNOWN' failure || exit 1
  fi
elif [[ $1 == push ]]; then
  revision=$(jq -r .payload preview.json | base64 -d | jq -er .revision)
  [[ $revision =~ ^[1-9][0-9]*$ ]]
  tag="preview-r$revision"
  oras push "$image:$tag" --artifact-type application/vnd.clusterdesk.catalog.v1 \
    --annotation org.opencontainers.image.source=https://github.com/zoom-jaredallen/cluster-desk-apps \
    "preview.json:$type"
  manifest=$(oras resolve "$image:$tag")
  test "$(oras manifest fetch "$image@$manifest" | jq -er '.layers[0].digest')" = "sha256:$(sha256sum preview.json | cut -d' ' -f1)"
  oras tag "$image@$manifest" preview
  test "$(oras resolve "$image:preview")" = "$manifest"
else
  exit 2
fi
