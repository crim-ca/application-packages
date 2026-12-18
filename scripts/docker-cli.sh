#!/bin/sh
# Usage: docker-cli.sh <module> <cli>
# Installs a wrapper for <cli> running in the Docker image declared by the module's CWL packages.
set -e
root=$(cd "$(dirname "$0")/.." && pwd)
img=$(grep -rhoE "dockerPull: .*" "$root/common/$1/src" --include=*.cwl | head -1 | cut -d' ' -f2)
mkdir -p "$HOME/bin"
printf '#!/bin/sh\nexec docker run --rm -v /tmp:/tmp -v "$PWD":"$PWD" -w "$PWD" %s %s "$@"\n' "$img" "$2" > "$HOME/bin/$2"
chmod +x "$HOME/bin/$2"
