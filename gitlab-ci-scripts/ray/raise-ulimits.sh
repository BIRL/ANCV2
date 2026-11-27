#!/usr/bin/env bash
# Raise soft ulimits to the hard maximum allowed for this user/session (per machine).
# Sourced by start-head.sh / start-worker.sh before ray start.
# To raise hard limits system-wide, configure /etc/security/limits.conf (requires root).

ray_raise_ulimit() {
  local opt="$1"
  local label="$2"
  local soft hard

  case "${opt}" in
    n) soft=$(ulimit -Sn); hard=$(ulimit -Hn) ;;
    l) soft=$(ulimit -Sl); hard=$(ulimit -Hl) ;;
    s) soft=$(ulimit -Ss); hard=$(ulimit -Hs) ;;
    *)
      echo "raise-ulimits: unknown option -${opt}" >&2
      return 1
      ;;
  esac

  if [ "${soft}" = "${hard}" ]; then
    echo "ulimit -${opt} (${label}): ${soft} (soft = hard max)"
    return 0
  fi

  if ulimit -"${opt}" "${hard}" 2>/dev/null; then
    echo "ulimit -${opt} (${label}): ${soft} -> $(ulimit -S"${opt}")"
    return 0
  fi

  echo "ulimit -${opt} (${label}): kept ${soft} (hard max ${hard} — may need root limits.conf)" >&2
  return 0
}

echo "Applying ulimits (soft → hard max on this host)..."
ray_raise_ulimit n "open files"
ray_raise_ulimit l "locked memory (KB)"
ray_raise_ulimit s "stack size (KB)"
