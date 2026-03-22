#!/bin/bash
export DISPLAY=:0
export XDG_CURRENT_DESKTOP=Cinnamon
"./venv/bin/python3" "main.py" > "./startup_error.log" 2>&1
