#!/bin/bash
# Build script for the patched Hotspot Manager package

echo "Building patched Hotspot Manager package..."

# fakeroot keeps root:root ownership inside the .deb without needing sudo.
if command -v fakeroot >/dev/null 2>&1; then
    fakeroot dpkg-deb --build hotspot-manager-package hotspot-manager-patched.deb
else
    dpkg-deb --build hotspot-manager-package hotspot-manager-patched.deb
fi

if [ $? -eq 0 ]; then
    echo "Package built successfully: hotspot-manager-patched.deb"
    echo ""
    echo "To install, run:"
    echo "sudo dpkg -i hotspot-manager-patched.deb"
    echo "sudo apt-get install -f  # If there are dependency issues"
else
    echo "Package build failed!"
    exit 1
fi
