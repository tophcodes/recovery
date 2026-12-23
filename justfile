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

# play the example binder with throwaway data
demo-binder *args:
    nix run .#demo-binder -- {{ args }}

# print the example binder as PDF files
print directory:
    nix run .#binder -- {{ directory }}

# print the sample in docs/ again
sample:
    install -m 644 "$(nix build --no-link --print-out-paths .#binder-sample)"/* docs/

# record the demo again, into docs/
record:
    install -m 644 "$(nix build --no-link --print-out-paths .#demo-recording)"/demo.* docs/

# make a new key and split it, with the numbers of the first example
split *args:
    nix run .#split -- {{ args }}

# write docs/options.md from the option declarations
options:
    install -m 644 "$(nix build --no-link --print-out-paths .#options-doc)" docs/options.md

# format all files
fmt:
    treefmt

# everything CI checks
check:
    nix flake check
