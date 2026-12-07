# Where pc1211-portal's shell scripts find its two dependencies: the shell
# side of paths.py. Sourced with `root` set to this repository's root:
#
#     root=$(cd "$(dirname "$0")/.." && pwd); . "$root/paths.sh"
#
# Staged in pc1211 (PLAN.md), they are the repository around this folder
# and its portal/ folder; once copied out (PLAN.md, step 3), ext/pc1211
# and ext/portal. PC1211_ROOT and PORTAL_ROOT, if set, say otherwise.
PC1211_ROOT=${PC1211_ROOT:-$(cd "$root/.." && pwd)}
PORTAL_ROOT=${PORTAL_ROOT:-$(cd "$root/../portal" && pwd)}
