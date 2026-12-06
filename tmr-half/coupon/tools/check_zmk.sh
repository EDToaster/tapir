#!/bin/sh
# Compile the documented strip overlay on a stock validation shield. Never flash this image.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
testdir=$(mktemp -d "$PWD/build/zmk-overlay.XXXXXX")
trap 'rm -rf "$testdir"' EXIT HUP INT TERM
awk '/^```dts$/{block=1; next} /^```$/{if(block)exit} block' docs/lighting.md > "$testdir/lighting.overlay"
test -s "$testdir/lighting.overlay"
cp tools/zmk-ci.conf "$testdir/lighting.conf"
docker run --rm --platform linux/amd64 -u "$(id -u):$(id -g)" -e HOME=/tmp -e ZEPHYR_BASE=/work/zmk/zephyr \
    -v "$testdir:/work" -w /work \
    zmkfirmware/zmk-build-arm:4.1-branch@sha256:56d1dbf8197a4d39650c09e95b558f57ce904ce7d9509ada9d025e12431b7066 \
    sh -ec '
        git init -q zmk
        cd zmk
        git fetch -q --depth=1 https://github.com/zmkfirmware/zmk.git 08a86e6690e06399334f8f52eca558ff12a09fbd
        git checkout -q --detach FETCH_HEAD
        west init -l app
        git init -q zephyr
        git -C zephyr fetch -q --depth=1 https://github.com/zmkfirmware/zephyr.git 10ba6d0cb38bc3d258775d27982f707599320085
        git -C zephyr checkout -q --detach FETCH_HEAD
        test "$(git -C zephyr rev-parse HEAD)" = 10ba6d0cb38bc3d258775d27982f707599320085
        git -C zephyr branch manifest-rev HEAD

        # Fetch the nRF app dependencies at the exact manifest revisions, not
        # shallow tips of unrelated branches, and skip HALs for other boards.
        west list -f "{name} {path} {url} {revision}" cmsis cmsis_6 hal_nordic mbedtls segger \
            tinycrypt zcbor zmk-studio-messages picolibc lvgl > /work/required-projects.txt
        while read -r name path url revision; do
                echo "Fetching $name at $revision"
                mkdir -p "$path"
                git -C "$path" init -q
                git -C "$path" fetch -q --depth=1 "$url" "$revision"
                git -C "$path" checkout -q --detach FETCH_HEAD
        done < /work/required-projects.txt
        west build -b nice_nano//zmk -s app -d /work/out -- -DSHIELD=tester_pro_micro \
            -DEXTRA_DTC_OVERLAY_FILE=/work/lighting.overlay -DEXTRA_CONF_FILE=/work/lighting.conf
        grep -Fx CONFIG_WS2812_STRIP_SPI=y /work/out/zephyr/.config
        grep -Fx CONFIG_PM_DEVICE=y /work/out/zephyr/.config
        grep -F '"'"'pinctrl-names = "default", "sleep";'"'"' /work/out/zephyr/zephyr.dts
        test -s /work/out/zephyr/zmk.uf2
    '
