#!/bin/sh
# Build rustydemon-cli (https://github.com/HoldMyBeer-gg/rustydemon) as a static Linux binary.
# Rusty Demon is AGPL-3.0 with the Commons Clause, for personal and educational use; it is built here,
# not copied into this repository.
#
#   sh tools/build_rustydemon_cli.sh [WORK_DIR]
#
# Needs git and a Rust toolchain (1.95 or newer). The binary ends up in
# WORK_DIR/rustydemon/target/x86_64-unknown-linux-musl/release/rustydemon-cli.
set -eu
WORK=${1:-build}
COMMIT=0aa2058c7e17a26bd49cc30bb548cfa2d88903d8   # tested 2026-12-09
mkdir -p "$WORK"
cd "$WORK"
if [ ! -d rustydemon ]; then
    git clone https://github.com/HoldMyBeer-gg/rustydemon.git
fi
cd rustydemon
git checkout -q "$COMMIT"
rustup target add x86_64-unknown-linux-musl
cargo build --release -p rustydemon-cli --target x86_64-unknown-linux-musl
echo "built: $(pwd)/target/x86_64-unknown-linux-musl/release/rustydemon-cli"
