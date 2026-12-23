# list recipes
default:
    @just --list

# rerun the tests on every change
dev:
    watchexec -w packages -- just test

# run the end-to-end tests, one build per case
test:
    nix build --no-link --print-build-logs .#recovery-tests

# try the program with throwaway data
demo *args:
    nix run .#demo -- {{ args }}

# format all files
fmt:
    treefmt

# everything CI checks
check:
    nix flake check
