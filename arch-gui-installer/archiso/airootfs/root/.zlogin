# Fix for screen readers.
if grep -Fq 'accessibility=' /proc/cmdline &> /dev/null; then
    setfont ter-v32n
fi