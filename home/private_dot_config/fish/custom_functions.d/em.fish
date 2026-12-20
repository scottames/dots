#!/bin/env fish

function em --description "Edit in new multiplexer pane, closes on exit" --wraps $EDITOR
    if set -q ZELLIJ
        zellij edit $argv
    end
end
