# tmux-cycle

Cycle through every window on the current tmux server without opening a picker.

| Key | Action |
| --- | --- |
| Prefix, then `N` (Shift+n) | Next window across sessions |
| Prefix, then `P` (Shift+p) | Previous window across sessions |

Tap either key again within tmux's `repeat-time` to continue without the
prefix. Sessions are visited by name, and windows within a session by index.
Next moves from the last window of one session to the first of the next;
previous does the reverse. The list wraps in both directions.

Requires **tmux 3.4 or later**. Navigation uses tmux commands only; there is no
background process or shell command running on each keypress.

## Install

### With TPM

Add this to `~/.tmux.conf` before the [TPM](https://github.com/tmux-plugins/tpm)
initialization line:

```tmux
set -g @plugin 'leocavalcante/tmux-cycle'
```

Reload the config with `tmux source-file ~/.tmux.conf`, then press Prefix, then
uppercase `I` to install.

### Without TPM

```sh
git clone https://github.com/leocavalcante/tmux-cycle.git ~/.tmux/plugins/tmux-cycle
```

Add this to `~/.tmux.conf` and reload it:

```tmux
run-shell '~/.tmux/plugins/tmux-cycle/tmux-cycle.tmux'
```

## Custom keys

Set either option before loading the plugin. Use distinct tmux key names.
The plugin binds them in the prefix table and replaces any previous binding
for the chosen keys.

```tmux
set -g @tmux-cycle-next-key 'F6'
set -g @tmux-cycle-prev-key 'F5'
```

If you change keys on a running server, unbind the old keys if you no longer
want them (for example, `tmux unbind-key N`).

## Tests

```sh
python3 -B -m unittest discover -s tests -v
```

Tests exercise the real bindings on temporary tmux servers, not your running
server.

## License

[MIT](LICENSE)
