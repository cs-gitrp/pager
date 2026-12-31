#!/usr/bin/env bash
# kubectl and kube-apiserver whose clock can be told what time it is.   bash build.sh v1.37.0 OUT_DIR
# Nothing in Kubernetes is changed: only Go's own time.Now is replaced while building (go build -overlay).
set -euo pipefail
version=$1 out=$(mkdir -p "$2" && cd "$2" && pwd) here=$(cd "$(dirname "$0")" && pwd) work=$(mktemp -d)
git clone -q --depth 1 --branch "$version" https://github.com/kubernetes/kubernetes "$work/k8s"
cd "$work/k8s"
export GOTOOLCHAIN="go$(cat .go-version)" CGO_ENABLED=0 GOFLAGS=-mod=mod GOWORK=
[ -d vendor ] && export GOFLAGS=-mod=vendor
[ -f go.work ] && unset GOFLAGS GOWORK
root=$(go env GOROOT)
sed 's/^func Now() Time {/func realNow() Time {/' "$root/src/time/time.go" > "$work/time.go"
grep -q '^func realNow() Time {' "$work/time.go"
printf '{"Replace": {"%s": "%s", "%s": "%s"}}' "$root/src/time/time.go" "$work/time.go" "$root/src/time/pager_clock.go" "$here/pager_clock.go" > "$work/overlay.json"
minor=${version#v1.} minor=${minor%%.*}
v=k8s.io/component-base/version
flags="-s -w -X $v.gitVersion=$version -X $v.gitMajor=1 -X $v.gitMinor=$minor -X k8s.io/client-go/pkg/version.gitVersion=$version"
go build -overlay "$work/overlay.json" -trimpath -ldflags "$flags" -o "$out/" ./cmd/kubectl ./cmd/kube-apiserver
chmod -R u+w "$work" && rm -rf "$work"
PAGER_NOW=1700000000 "$out/kubectl" version --client
