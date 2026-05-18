#!/bin/bash

# Daytime клиент (RFC-867)
# Подключается к серверу по TCP порту 13 и получает строку с датой/временем

SERVER="time.nist.gov"
PORT=13
TIMEOUT=5

usage() {
    echo "Usage: $0 [-s server] [-p port] [-t timeout]"
    echo "  -s server   Daytime server address (default: $SERVER)"
    echo "  -p port     Server port (default: $PORT)"
    echo "  -t timeout  Connection timeout in seconds (default: $TIMEOUT)"
    exit 1
}

while getopts "s:p:t:h" opt; do
    case $opt in
        s) SERVER="$OPTARG" ;;
        p) PORT="$OPTARG" ;;
        t) TIMEOUT="$OPTARG" ;;
        h) usage ;;
        *) usage ;;
    esac
done

echo "Connecting to $SERVER:$PORT..."

check_network() {
    if ! ping -c 1 -W 2 "$SERVER" &>/dev/null; then
        echo "Error: Cannot reach server $SERVER (ping failed)" >&2
        return 1
    fi
}

get_daytime_devtcp() {
    if ! command -v timeout &>/dev/null; then
        echo "Error: 'timeout' command required for /dev/tcp method" >&2
        return 1
    fi

    exec 3<>/dev/tcp/"$SERVER"/"$PORT" 2>/dev/null || return 1

    local response
    response=$(timeout "$TIMEOUT" cat <&3 2>/dev/null) || {
        exec 3<&-
        exec 3>&-
        return 1
    }

    exec 3<&-
    exec 3>&-

    if [ -n "$response" ]; then
        echo "Server response:"
        echo "$response"
        return 0
    fi
    return 1
}

get_daytime_nc() {
    if ! command -v nc &>/dev/null; then
        echo "Error: 'nc' (netcat) not found" >&2
        return 1
    fi

    local response
    response=$(echo "" | nc -w "$TIMEOUT" "$SERVER" "$PORT" 2>/dev/null) || return 1

    if [ -n "$response" ]; then
        echo "Server response:"
        echo "$response"
        return 0
    fi
    return 1
}

get_daytime() {
    if get_daytime_devtcp; then
        return 0
    fi

    if get_daytime_nc; then
        return 0
    fi

    echo "Error: Failed to receive data from $SERVER:$PORT" >&2
    return 1
}

if ! get_daytime; then
    echo "Possible causes:" >&2
    echo "  - Server is unavailable or blocked" >&2
    echo "  - No network connection" >&2
    echo "  - Firewall is blocking the connection" >&2
    echo "  - The server does not support the Daytime protocol" >&2
    echo "" >&2
    echo "Tip: To set up a local Daytime server, run:" >&2
    echo "  sudo apt install xinetd && sudo systemctl enable --now daytime" >&2
    exit 1
fi
