#!/usr/bin/env bash
# Exporta los cambios de mzing sobre cada base como parches, en parches/linux y parches/windows:
# Linux sobre linux-base (bloodborne_linux 03042c0), Windows sobre windows-upstream-1.9.9 (Supermedo).
# Las rutas de los parches son las de cada port (sin linux/ ni windows/ delante).
set -euo pipefail
readonly CARPETA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$CARPETA"
for port in linux windows; do
	base=$([[ $port == linux ]] && echo linux-base || echo windows-upstream-1.9.9)
	rm -f "parches/$port"/*.patch
	mkdir -p "parches/$port"
	# Hasta la importación (git subtree add), los commits del port tienen sus rutas sin prefijo: esos
	# primero, y luego los que tocan su carpeta en este repo, con la numeración seguida.
	merge=$(git log --format=%H --grep="^Bring in the ${port^} port" -1)
	tip=$(git rev-parse "$merge^2")
	git format-patch -q "$base..$tip" -o "parches/$port"
	n=$(ls "parches/$port" | wc -l)
	git format-patch -q --start-number $((n + 1)) --relative="$port" "$merge..HEAD" -o "parches/$port" -- "$port"
	echo "==> $port: $(ls "parches/$port" | wc -l) parches"
done
