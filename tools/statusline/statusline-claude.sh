#!/bin/bash
# Claude Code statusline provider.
# Output example: Sonnet 4.6  🟢 ctx 25%  · alice
input=$(cat)
# Keep the latest input for debugging field names
echo "$input" > /tmp/claude-statusline-last.json

# Current logged-in account's display name, fallback to system user
LABEL=$(jq -r '.oauthAccount.displayName // empty' ~/.claude.json 2>/dev/null)
[ -z "$LABEL" ] && LABEL="$USER"

j() { echo "$input" | jq -r "$1 // empty" 2>/dev/null; }

model=$(j '.model.display_name')

# Context usage: prefer the provided percentage, else compute from tokens
ctx=$(j '.context_window.used_percentage')
if [ -z "$ctx" ]; then
  used=$(j '.context_window.current_usage | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))')
  size=$(j '.context_window.context_window_size')
  [ -n "$used" ] && [ -n "$size" ] && [ "$size" != "0" ] && ctx=$(( used * 100 / size ))
fi
ctx=${ctx%%.*}

# Format a reset time (epoch seconds or ISO string) with a date format
fmt_time() {
  local v="$1" f="$2" e
  [ -z "$v" ] && return
  if [[ "$v" =~ ^[0-9]+$ ]]; then
    e=$v
  else
    e=$(date -j -u -f "%Y-%m-%dT%H:%M:%S" "${v%%.*}" +%s 2>/dev/null) || return
  fi
  date -r "$e" +"$f"
}

h5=$(j '.rate_limits.five_hour.used_percentage'); h5=${h5%%.*}
h5r=$(fmt_time "$(j '.rate_limits.five_hour.resets_at')" "%H:%M")
d7=$(j '.rate_limits.seven_day.used_percentage'); d7=${d7%%.*}
d7r=$(fmt_time "$(j '.rate_limits.seven_day.resets_at')" "%m-%d %H:%M")

# Colored dot per usage: green < 50%, yellow < 80%, red otherwise
dot() {
  local v="$1"
  if [ "$v" -ge 80 ]; then echo "🔴"; elif [ "$v" -ge 50 ]; then echo "🟡"; else echo "🟢"; fi
}

parts=()
[ -n "$model" ] && parts+=("$model")
[ -n "$ctx" ] && parts+=("$(dot "$ctx") ctx ${ctx}%")
if [ -n "$h5" ]; then s="$(dot "$h5") 5h ${h5}%"; [ -n "$h5r" ] && s+=" ↻ $h5r"; parts+=("$s"); fi
if [ -n "$d7" ]; then s="$(dot "$d7") 7d ${d7}%"; [ -n "$d7r" ] && s+=" ↻ $d7r"; parts+=("$s"); fi
parts+=("· $LABEL")

out=""
for p in "${parts[@]}"; do
  [ -n "$out" ] && out+="  "
  out+="$p"
done
printf '%s' "$out"
