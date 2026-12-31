#!/bin/zsh -f
umask 077
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
printf '\nCodex Monitor · MacBook einrichten\n\n'
installer="${0:A:h}/setup_mac.py"
result=1
if [[ ! -f "$installer" ]]; then
    echo "Bitte das ZIP vollständig entpacken und alle Dateien im gleichen Ordner lassen."
else
    interpreter=""
    for candidate in /opt/homebrew/bin/python3 /usr/local/bin/python3 "$HOME/.pyenv/shims/python3" "$HOME/.local/bin/python3" /usr/bin/python3; do
        [[ -x "$candidate" ]] || continue
        if "$candidate" -I -B -c 'import sys, ssl, sqlite3; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
            interpreter="$candidate"
            break
        fi
    done
    if [[ -z "$interpreter" ]]; then
        echo "Bitte zuerst Python 3.9 oder neuer mit SSL und SQLite bereitstellen."
    else
        "$interpreter" -I -B "$installer"
        result=$?
    fi
fi
printf '\nZum Schließen die Eingabetaste drücken. '
read -r
exit "$result"
