#!/bin/bash

# Console Screensaver with Large Text Clocks
# Большие текстовые часы, меняющие своё расположение на экране

# Clear screen and hide cursor
clear
tput civis

# Initialize random generator seed from current time
SEED=$(date +%s)

# Multiplicative random number generator parameters
A=1664525
C=1013904223
M=4294967296  # 2^32

# Clock dimensions (3x5 digits)
CLOCK_HEIGHT=5
DIGIT_WIDTH=4  # 3 chars + 1 space between digits
COLON_WIDTH=2  # 1 char + 1 space

# Time interval for position update (seconds)
POSITION_UPDATE_INTERVAL=10
LAST_POSITION_UPDATE=0

# Current clock position
POS_X=1
POS_Y=1

# Previous clock position (for erasing)
OLD_POS_X=1
OLD_POS_Y=1

# Flag to indicate position changed
POSITION_CHANGED=0

# Last displayed time
LAST_TIME=""

# Current clock width (for erasing) - calculate initial width for "00:00:00"
CURRENT_CLOCK_WIDTH=29  # 8 digits * 4 + 2 colons * 2 - 1 = 29

# Get terminal size dynamically
get_terminal_size() {
    # Read terminal dimensions
    read -r TERM_ROWS TERM_COLS < <(stty size 2>/dev/null || echo "24 80")
}

# Generate next random number using multiplicative algorithm
next_random() {
    SEED=$(( (A * SEED + C) % M ))
    echo $SEED
}

# Get random number in range [min, max]
random_in_range() {
    local min=$1
    local max=$2
    local rand=$(next_random)
    local range=$((max - min + 1))
    echo $(( (rand % range) + min ))
}

# Get digit line - returns specific line of a digit (0-4)
get_digit_line() {
    local digit=$1
    local line=$2
    
    case $digit in
        0)
            case $line in
                0) echo "███" ;;
                1) echo "█ █" ;;
                2) echo "█ █" ;;
                3) echo "█ █" ;;
                4) echo "███" ;;
            esac
            ;;
        1)
            case $line in
                0) echo "  █" ;;
                1) echo "  █" ;;
                2) echo "  █" ;;
                3) echo "  █" ;;
                4) echo "  █" ;;
            esac
            ;;
        2)
            case $line in
                0) echo "███" ;;
                1) echo "  █" ;;
                2) echo "███" ;;
                3) echo "█  " ;;
                4) echo "███" ;;
            esac
            ;;
        3)
            case $line in
                0) echo "███" ;;
                1) echo "  █" ;;
                2) echo "███" ;;
                3) echo "  █" ;;
                4) echo "███" ;;
            esac
            ;;
        4)
            case $line in
                0) echo "█ █" ;;
                1) echo "█ █" ;;
                2) echo "███" ;;
                3) echo "  █" ;;
                4) echo "  █" ;;
            esac
            ;;
        5)
            case $line in
                0) echo "███" ;;
                1) echo "█  " ;;
                2) echo "███" ;;
                3) echo "  █" ;;
                4) echo "███" ;;
            esac
            ;;
        6)
            case $line in
                0) echo "███" ;;
                1) echo "█  " ;;
                2) echo "███" ;;
                3) echo "█ █" ;;
                4) echo "███" ;;
            esac
            ;;
        7)
            case $line in
                0) echo "███" ;;
                1) echo "  █" ;;
                2) echo "  █" ;;
                3) echo "  █" ;;
                4) echo "  █" ;;
            esac
            ;;
        8)
            case $line in
                0) echo "███" ;;
                1) echo "█ █" ;;
                2) echo "███" ;;
                3) echo "█ █" ;;
                4) echo "███" ;;
            esac
            ;;
        9)
            case $line in
                0) echo "███" ;;
                1) echo "█ █" ;;
                2) echo "███" ;;
                3) echo "  █" ;;
                4) echo "███" ;;
            esac
            ;;
    esac
}

# Get colon line
get_colon_line() {
    local line=$1
    case $line in
        0) echo " " ;;
        1) echo "█" ;;
        2) echo " " ;;
        3) echo "█" ;;
        4) echo " " ;;
    esac
}

# Get current time as HH:MM:SS
get_time() {
    date +%H:%M:%S
}

# Calculate clock width based on time string
calculate_clock_width() {
    local time_str=$1
    local width=0
    
    for ((i=0; i<${#time_str}; i++)); do
        local char="${time_str:$i:1}"
        if [[ "$char" == ":" ]]; then
            width=$((width + COLON_WIDTH))
        else
            width=$((width + DIGIT_WIDTH))
        fi
    done
    
    echo $width
}

# Erase clock from old position
erase_clock() {
    local old_x=$1
    local old_y=$2
    local width=$3
    
    # Erase each line of the clock
    for ((line=0; line<CLOCK_HEIGHT; line++)); do
        tput cup $((old_y + line)) $old_x
        # Print spaces to erase
        printf "%${width}s" ""
    done
}

# Update clock position randomly
update_position() {
    local time_str=$(get_time)
    
    # Get current terminal size before calculating position
    get_terminal_size
    
    # Update clock width for erasing
    CURRENT_CLOCK_WIDTH=$(calculate_clock_width "$time_str")
    
    # Save current position as old position before changing
    OLD_POS_X=$POS_X
    OLD_POS_Y=$POS_Y
    
    # Calculate valid position range
    local max_x=$((TERM_COLS - CURRENT_CLOCK_WIDTH))
    local max_y=$((TERM_ROWS - CLOCK_HEIGHT))
    
    # Ensure we don't go negative and have reasonable range
    if (( max_x < 2 )); then max_x=2; fi
    if (( max_y < 2 )); then max_y=2; fi
    
    # Generate new random position (must be different from current)
    local new_x=$POS_X
    local new_y=$POS_Y
    local attempts=0
    local max_attempts=100
    
    # Keep generating until we get a different position (with limit)
    while (( new_x == POS_X && new_y == POS_Y && attempts < max_attempts )); do
        new_x=$(random_in_range 1 $max_x)
        new_y=$(random_in_range 1 $max_y)
        ((attempts++))
    done
    
    # If we couldn't find a different position, force a change
    if (( new_x == POS_X && new_y == POS_Y )); then
        if (( new_x < max_x )); then
            ((new_x++))
        else
            new_x=1
        fi
    fi
    
    # Set new position and mark as changed
    POS_X=$new_x
    POS_Y=$new_y
    POSITION_CHANGED=1
}

# Draw the clock at current position
draw_clock() {
    local time_str=$1
    
    # Erase old clock if position changed and we have valid width
    if (( POSITION_CHANGED == 1 && CURRENT_CLOCK_WIDTH > 0 )); then
        # Erase clock from old position
        erase_clock $OLD_POS_X $OLD_POS_Y $CURRENT_CLOCK_WIDTH
        POSITION_CHANGED=0
    fi
    
    # Draw each line
    for ((line=0; line<5; line++)); do
        # Position cursor at start of line
        tput cup $((POS_Y + line)) $POS_X
        
        # Build the entire line
        local output=""
        for ((i=0; i<${#time_str}; i++)); do
            local char="${time_str:$i:1}"
            
            if [[ "$char" == ":" ]]; then
                output+="$(get_colon_line $line) "
            else
                output+="$(get_digit_line $char $line) "
            fi
        done
        
        # Print the line
        printf "%s" "$output"
    done
}

# Cleanup function
cleanup() {
    clear
    tput cnorm
    exit 0
}

# Set trap for clean exit
trap cleanup INT TERM EXIT

# Main loop
main() {
    # Get initial terminal size
    get_terminal_size
    
    # Clear screen once at start
    clear
    
    # Initialize position update time to 0 so position updates immediately on first check
    LAST_POSITION_UPDATE=0
    
    while true; do
        # Get current time and seconds atomically in ONE call
        local current_time
        local current_seconds
        read current_seconds current_time < <(date '+ %s %H:%M:%S')
        
        # Update position if 10 seconds passed (or on first run)
        if (( current_seconds - LAST_POSITION_UPDATE >= POSITION_UPDATE_INTERVAL )); then
            update_position
            LAST_POSITION_UPDATE=$current_seconds
        fi
        
        # Draw the clock if time changed OR position changed
        if [[ "$current_time" != "$LAST_TIME" ]] || (( POSITION_CHANGED == 1 )); then
            draw_clock "$current_time"
            LAST_TIME=$current_time
        fi
        
        # Small delay to prevent CPU spinning
        sleep 0.1
    done
}

# Run main loop
main
