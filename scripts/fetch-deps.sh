#!/usr/bin/env bash
# The pinned third-party sources for a Linux build (the GitHub release workflow; docs/RELEASE_PIPELINE.md): SDL and ENet at
# the tags and commits scripts/fetch-deps.ps1 pins, cloned from GitHub and checked. Android needs nothing else (the NDK has
# the GLES headers). Safe to run again: an existing tree is verified, not replaced.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tp="$root/third_party"
mkdir -p "$tp"

pinned() {  # name url tag commit
    local name="$1" url="$2" tag="$3" commit="$4"
    if [ ! -d "$tp/$name/.git" ]; then
        echo "[deps] cloning $name $tag"
        git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" "$url" "$tp/$name"
    fi
    local head
    head=$(git -C "$tp/$name" rev-parse HEAD)
    if [ "$head" != "$commit" ]; then
        echo "[deps] $name is at $head, expected $commit ($tag)" >&2
        exit 1
    fi
    echo "[deps] $name verified at $commit"
}

pinned SDL https://github.com/libsdl-org/SDL.git release-3.4.20 f00dc919ca35b9756316e86c4777392de442f9b2
pinned enet https://github.com/lsalzman/enet.git v1.3.18 2662c0de09e36f2a2030ccc2c528a3e4c9e8138a
