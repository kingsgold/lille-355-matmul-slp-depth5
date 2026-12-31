#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test -f runs/ready
echo 'Queued cold replay'
exec bash batch.sh
