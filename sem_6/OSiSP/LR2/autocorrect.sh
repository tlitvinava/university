#!/bin/bash

export LC_ALL=C.UTF-8
export LANG=C.UTF-8

if [ $# -eq 0 ]; then
    echo "Usage: $0 <input_file> [output_file]" >&2
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_FILE="$2"

if [ ! -f "$INPUT_FILE" ]; then
    echo "Error: File '$INPUT_FILE' not found" >&2
    exit 1
fi

if [ ! -r "$INPUT_FILE" ]; then
    echo "Error: File '$INPUT_FILE' is not readable" >&2
    exit 1
fi

result=$(cat "$INPUT_FILE" | gawk '
BEGIN {
    lower_rus = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    upper_rus = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
}

function to_upper(ch, i) {
    if (ch >= "a" && ch <= "z") return toupper(ch)
    if (ch >= "A" && ch <= "Z") return ch
    i = index(lower_rus, ch)
    if (i > 0) return substr(upper_rus, i, 1)
    return ch
}

{
    line = $0
    n = length(line)
    new_line = ""
    
    i = 1
    while (i <= n && substr(line, i, 1) ~ /[[:space:]]/) {
        new_line = new_line substr(line, i, 1)
        i++
    }
    if (i <= n) {
        ch = substr(line, i, 1)
        new_line = new_line to_upper(ch)
        i++
    }
    
    while (i <= n) {
        ch = substr(line, i, 1)
        prev = (i > 1) ? substr(line, i-1, 1) : ""
        
        if (ch == "." && prev !~ /[0-9]/) {
            new_line = new_line ch
            i++
            while (i <= n && substr(line, i, 1) ~ /[[:space:]]/) {
                new_line = new_line substr(line, i, 1)
                i++
            }
            if (i <= n) {
                ch = substr(line, i, 1)
                new_line = new_line to_upper(ch)
                i++
            }
        }
        else if (ch == "!") {
            new_line = new_line ch
            i++
            while (i <= n && substr(line, i, 1) ~ /[[:space:]]/) {
                new_line = new_line substr(line, i, 1)
                i++
            }
            if (i <= n) {
                ch = substr(line, i, 1)
                new_line = new_line to_upper(ch)
                i++
            }
        }
        else if (ch == "?") {
            new_line = new_line ch
            i++
            while (i <= n && substr(line, i, 1) ~ /[[:space:]]/) {
                new_line = new_line substr(line, i, 1)
                i++
            }
            if (i <= n) {
                ch = substr(line, i, 1)
                new_line = new_line to_upper(ch)
                i++
            }
        }
        else {
            new_line = new_line ch
            i++
        }
    }
    print new_line
}
')

if [ -n "$OUTPUT_FILE" ]; then
    echo "$result" > "$OUTPUT_FILE"
else
    echo "$result"
fi
