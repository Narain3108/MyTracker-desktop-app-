#!/bin/bash

# Check if running under Wayland
if [ "$XDG_SESSION_TYPE" = "wayland" ]; then
    echo "Running in Wayland mode"
    export QT_QPA_PLATFORM=wayland
else
    echo "Running in X11 mode"
fi

# Run the tracker
source venv/bin/activate
python main.py