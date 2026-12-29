#!/usr/bin/env bash
# Compila los ports de mzing con podman: ./compilar.sh (los dos, Linux y luego Windows) | linux | windows
#   linux:   contenedor de Arch, como sus releases. Deja el AppImage en salida/ y lo instala en
#            ~/.local/share/mzing-bloodborne (MZING_DIR cambia la carpeta), con su ícono y su entrada en el
#            menú de aplicaciones. Si esa versión (commit y cambios locales) ya está compilada, solo la
#            instala; para recompilarla igual, borrar salida/.linux-version.
#   windows: compilación cruzada (windows/packaging/cross). Deja el zip en salida/.
# El contenedor monta el repo entero (los submódulos tienen su .git en .git/modules de la raíz).
set -euo pipefail

readonly CARPETA="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -eq 0 ]]; then  # los dos, cada uno en su propio proceso; si uno falla, el otro se intenta igual
	fallo=0
	"$0" linux || { echo "==> ERROR: falló la compilación de Linux" >&2; fallo=1; }
	"$0" windows || { echo "==> ERROR: falló la compilación de Windows" >&2; fallo=1; }
	exit $fallo
fi
readonly PORT="$1"
[[ "$PORT" == linux || "$PORT" == windows ]] || { echo "uso: $0 [linux|windows]" >&2; exit 1; }
command -v podman > /dev/null || { echo "ERROR: falta podman (sudo pacman -S podman)" >&2; exit 1; }
readonly FUENTE="$CARPETA/$PORT"
readonly CACHE="$CARPETA/.cache-compilacion-$PORT"
mkdir -p "$CACHE" "$CARPETA/salida"

contenedor() {  # imagen, comando
	podman run --rm --network host --userns=keep-id -e HOME=/home/builder \
		-v "$CARPETA":/src -v "$CACHE":/home/builder -w "/src/$PORT" "$1" bash -c "$2"
}

if [[ "$PORT" == windows ]]; then
	podman build --network host -t bbport-pc-cross "$FUENTE/packaging/cross"
	contenedor bbport-pc-cross 'bash packaging/cross/build.sh'
	mv -f "$FUENTE/dist/mzing-bloodborne-windows.zip" "$CARPETA/salida/mzing-bloodborne-windows-x64.zip"
	echo "==> Listo: $CARPETA/salida/mzing-bloodborne-windows-x64.zip"
	exit 0
fi

readonly RESULTADO="$CARPETA/salida/mzing-bloodborne-x86_64.AppImage"
readonly MARCA="$CARPETA/salida/.linux-version"
readonly INSTALADO="${MZING_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/mzing-bloodborne}"

# El commit más una huella de los cambios sin commit y los archivos nuevos de linux/ y de comun/ (el
# AppImage lleva el launcher compartido y dos módulos del de Windows: los ajustes para este PC).
version_fuente() (
	cd -- "$FUENTE"
	git rev-parse HEAD:linux HEAD:comun HEAD:windows/launcher/bbport_{hardware,profile,save_manager,saves,character,trophies,pad,pad_art,theme}.py HEAD:windows/scripts/{rebirth,esd,quit_menu,hud_layout,pc_menu}.py HEAD:windows/src/{runtime_rebirth.c,local_chalice.cpp,lc_desc.cpp,lc_desc.h,lc_platform.cpp,lc_platform.h,offline_slot.cpp,offline_slot.h} HEAD:windows/data/local_chalice
	{ git diff --binary HEAD -- . ../comun ../windows/launcher/bbport_{hardware,profile,save_manager,saves,character,trophies,pad,pad_art,theme}.py ../windows/scripts/{rebirth,esd,quit_menu,hud_layout,pc_menu}.py ../windows/src/{runtime_rebirth.c,local_chalice.cpp,lc_desc.cpp,lc_desc.h,lc_platform.cpp,lc_platform.h,offline_slot.cpp,offline_slot.h} ../windows/data/local_chalice; git ls-files -z -o --exclude-standard -- . ../comun | xargs -0r sha256sum; } | sha256sum
)

instalar() {
	mkdir -p "$INSTALADO"
	local destino="$INSTALADO/mzing-bloodborne-x86_64.AppImage" icono="$INSTALADO/mzing.png"
	# Se renombra encima: un AppImage abierto sigue andando desde su archivo.
	install -m755 "$RESULTADO" "$destino.nuevo"
	mv -f "$destino.nuevo" "$destino"
	install -m644 "$FUENTE/launcher/bloodborne.png" "$icono"
	# La misma entrada que escribe el botón «Menú de aplicaciones» del launcher (bbport_shortcut).
	python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import bbport_shortcut as s
print(s.write_entry(s.applications_dir(), sys.argv[2], sys.argv[3]))' "$FUENTE/launcher" "$destino" "$icono" |
		sed 's/^/==> Menú de aplicaciones: /'
	echo "==> Instalado: $destino"
}

version="$(version_fuente)"
if [[ -s "$RESULTADO" && -f "$MARCA" && "$(<"$MARCA")" == "$version" ]]; then
	echo "==> Esa versión ya está compilada"
	instalar
	exit 0
fi
# Nombre completo de la imagen base: podman no siempre resuelve los cortos.
sed 's|^FROM archlinux:|FROM docker.io/library/archlinux:|' "$FUENTE/packaging/appimage-arch.Dockerfile" |
	podman build --network host -t bbport-appimage-arch -f - "$FUENTE/packaging"
contenedor bbport-appimage-arch 'set -euo pipefail; bash build.sh; bash tools/build_dlss.sh; bash packaging/appimage-sharun.sh'
cp "$FUENTE/dist/mzing-bloodborne-x86_64.AppImage" "$RESULTADO.nuevo"
mv -f "$RESULTADO.nuevo" "$RESULTADO"
# La versión que había al empezar: si el código cambió mientras tanto, la próxima vez recompila.
echo "$version" > "$MARCA"
echo "==> Listo: $RESULTADO"
instalar
