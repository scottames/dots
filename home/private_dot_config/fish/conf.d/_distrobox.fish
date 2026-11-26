#!/bin/env fish

# Herdr requests a box for this shell only. Every fallback skips the picker.
if set -q DOTS_AUTO_DISTROBOX
    set -l box "$DOTS_AUTO_DISTROBOX"
    set -e DOTS_AUTO_DISTROBOX
    if status is-login; and status is-interactive; and not is_container >/dev/null
        and test -n "$box"; and type -q podman distrobox
        # A running box may still be initializing. Ignore markers from older starts.
        set -l fmt '{{if eq .State.Status "running"}}{{println .ID}}{{.State.StartedAt.Format "2006-01-02T15:04:05.999999999Z07:00"}}{{end}}'
        set -l run (podman container inspect --format "$fmt" -- "$box" 2>/dev/null)
        if test (count $run) -eq 2
            podman logs --since "$run[2]" "$run[1]" 2>/dev/null | grep -Fx container_setup_done >/dev/null
            if test "$pipestatus" = "0 0"
                distrobox enter "$box"; or printf 'Could not enter %s; using host Fish.\n' "$box" >&2
            end
        end
    end
    return
end

# prompt to launch into distrobox container on shell start
#   if not launched from inside container
if status --is-login
    and not is_container >/dev/null
    and not $IS_MAC

    if type -q gum
        and type -q distrobox-host-exec

        set -l box (
          begin
            distrobox ls --no-color | grep -v Exited | tail -n +2 | tr -s ' ' | cut -d '|' -f 2,4 | string trim | sort
            echo "none | default shell"
          end | gum filter --timeout=10s --header="distrobox?" --placeholder="" \
              | cut -d '|' -f 1 | string trim
        )

        if test -n "$box"
            and test "$box" != none
            distrobox enter $box
        end
    else
        if not type -q gum
            printf "\n$WARNING missing gum\n"
        else if not type -q distrobox-host-exec
            printf "\n$WARNING missing distrobox-host-exec\n"
        end
    end
end
