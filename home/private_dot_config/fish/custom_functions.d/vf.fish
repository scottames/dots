#!/bin/env fish

function vf --wraps fd
    fd --type f --hidden --exclude .git \
        | fzf --reverse \
        | xargs nvim
end
