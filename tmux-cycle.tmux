#!/bin/sh
set -eu

read_key() {
    key=$(tmux show-option -gqv "$1") || return
    key=${key:-$2}
    # A trailing semicolon in a tmux command argument must be escaped.
    case $key in
        *';') key="${key%;}\\;" ;;
    esac
    printf '%s\n' "$key"
}

next_key=$(read_key @tmux-cycle-next-key N)
prev_key=$(read_key @tmux-cycle-prev-key P)

# After switch-client, the command queue still targets the old session.
# Find the client's new session by ID, without interpolating names into commands.
attached_session_id='#{S:#{?#{==:#{session_name},#{client_session}},#{session_id},}}'

tmux bind-key -r -T prefix -N 'Next window across sessions' -- "$next_key" \
    if-shell -F '#{&&:#{window_end_flag},#{>:#{server_sessions},1}}' \
    "switch-client -n; run-shell -C 'select-window -t \"${attached_session_id}:{start}\"'" \
    "select-window -t ':{next}'"

tmux bind-key -r -T prefix -N 'Previous window across sessions' -- "$prev_key" \
    if-shell -F '#{&&:#{window_start_flag},#{>:#{server_sessions},1}}' \
    "switch-client -p; run-shell -C 'select-window -t \"${attached_session_id}:{end}\"'" \
    "select-window -t ':{previous}'"
