#!/usr/bin/env bash
set -euo pipefail
case "$(uname -m)" in
  x86_64) arch=amd64; hash=a7f81ce08007091b86d8bd696eb4d86b8d0f2e1b9f6c714be62f82f96a594496;;
  aarch64) arch=arm64; hash=440cf7add0aee27ebc93fada965523c1dc2e0ab340d4348da2215737fc0d76ad;;
  *) exit 1;;
esac
curl -fsSL --proto '=https' "https://get.helm.sh/helm-v3.19.0-linux-$arch.tar.gz" -o "$RUNNER_TEMP/helm.tgz"
echo "$hash  $RUNNER_TEMP/helm.tgz" | sha256sum -c -
tar -xzf "$RUNNER_TEMP/helm.tgz" -C "$RUNNER_TEMP" "linux-$arch/helm"
echo "$RUNNER_TEMP/linux-$arch" >>"$GITHUB_PATH"
python3 -m venv "$RUNNER_TEMP/py"
"$RUNNER_TEMP/py/bin/pip" install --only-binary=:all: --no-deps PyYAML==6.0.3
echo "$RUNNER_TEMP/py/bin" >>"$GITHUB_PATH"
