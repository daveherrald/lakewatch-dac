# Sourced by zsh when ZDOTDIR points here. Used by the recording harness
# so the shell starts with a clean prompt + interactive comments enabled
# without needing visible setup commands inside the tape.
PROMPT='%F{cyan}lakewatch%f $ '
PS2='%F{cyan}lakewatch%f $ '
RPROMPT=
setopt interactive_comments
unset HISTFILE

# bat picks up theme and style from the config file so the visible bat
# command in the recording stays a clean `bat -lyaml <file>`.
export BAT_CONFIG_PATH="$ZDOTDIR/bat-config"

# Shadow the lakewatch binary with a shell function that auto-preserves
# color when stdout is a pipe (head/grep/tail). When stdout is a real TTY
# the function calls the binary directly. The 'script' trick fakes a TTY
# for the binary, then we strip the typescript header from line 1 so it
# doesn't render as garbage.
lakewatch() {
  local lw
  lw=$(whence -p lakewatch)
  # Only the `list <type>` table output benefits from faking a TTY through
  # a pipe. Every other subcommand (`get`, `permissions`, `apply`, anything
  # with --output) returns YAML or JSON and should go straight to stdout so
  # bat / jq can parse it without ANSI noise.
  if [[ -t 1 ]] || [[ "$1" != "list" ]] || [[ " $* " == *" --output "* ]] || [[ " $* " == *" -o "* ]]; then
    "$lw" "$@"
  else
    "$ZDOTDIR/pty-run.py" "$lw" "$@" | tr -d '\r'
  fi
}

clear
