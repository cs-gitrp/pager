#!/usr/bin/env bash
# kubectl and kube-apiserver whose clock can be told what time it is.   bash build.sh v1.37.0 OUT_DIR
# Nothing in Kubernetes is changed: it is built with a copy of Go in which only time.Now is replaced (pager_clock.go).
set -euo pipefail
version=$1 out=$(mkdir -p "$2" && cd "$2" && pwd) here=$(cd "$(dirname "$0")" && pwd) work=$(mktemp -d)
git clone -q --depth 1 --branch "$version" https://github.com/kubernetes/kubernetes "$work/k8s"
cd "$work/k8s"
cp -r "$(GOTOOLCHAIN="go$(cat .go-version)" go env GOROOT)" "$work/go"
chmod -R u+w "$work/go"
export GOROOT="$work/go" GOTOOLCHAIN=local CGO_ENABLED=0 PATH="$work/go/bin:$PATH"
sed -i 's/^func Now() Time {/func realNow() Time {/' "$GOROOT/src/time/time.go"
grep -q '^func realNow() Time {' "$GOROOT/src/time/time.go"
cp "$here/pager_clock.go" "$GOROOT/src/time/"
minor=${version#v1.} minor=${minor%%.*}
v=k8s.io/component-base/version
go build -trimpath -ldflags "-s -w -X $v.gitVersion=$version -X $v.gitMajor=1 -X $v.gitMinor=$minor" -o "$out/" ./cmd/kubectl ./cmd/kube-apiserver
rm -rf "$work"
"$out/kubectl" version --client
"$out/kube-apiserver" --version
