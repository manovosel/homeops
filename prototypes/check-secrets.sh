#!/usr/bin/env bash
# Scan the given files for secret-shaped content.
#
# Prints only "file:line: pattern-name" for every match; the matching text is never printed.
#
# Patterns:
#   pem-private-key   a PEM private key header
#   wireguard-key     a 44-character base64 value ending in "=" (WireGuard-style key)
#   secret-key-value  a case-insensitive key/value shape: one of the keywords below, followed by
#                     ":" or "=" and a non-empty value (a plain word such as a volume named
#                     filegator_private does not match)
#
# Exit status: 1 if any pattern matched, 2 on usage or unreadable-file errors, 0 otherwise.
set -u

if [ "$#" -eq 0 ]; then
  echo "usage: check-secrets.sh <files...>" >&2
  exit 2
fi

pem_re='-----BEGIN [A-Z ]*PRIVATE KEY-----'
key_re='(^|[^A-Za-z0-9+/=])[A-Za-z0-9+/]{43}=([^A-Za-z0-9+/=]|$)'
kv_re='(password|passwd|secret|token|apikey|api_key|psk|preshared)[[:space:]]*[:=][[:space:]]*[^[:space:]]'

found=0
unreadable=0

for file in "$@"; do
  if [ ! -f "$file" ] || [ ! -r "$file" ]; then
    echo "check-secrets.sh: cannot read $file" >&2
    unreadable=1
    continue
  fi
  lineno=0
  while IFS= read -r line || [ -n "$line" ]; do
    lineno=$((lineno + 1))
    if [[ $line =~ $pem_re ]]; then
      echo "$file:$lineno: pem-private-key"
      found=1
    fi
    if [[ $line =~ $key_re ]]; then
      echo "$file:$lineno: wireguard-key"
      found=1
    fi
    if [[ ${line,,} =~ $kv_re ]]; then
      echo "$file:$lineno: secret-key-value"
      found=1
    fi
  done < "$file"
done

if [ "$found" -eq 1 ]; then
  exit 1
fi
if [ "$unreadable" -eq 1 ]; then
  exit 2
fi
exit 0
