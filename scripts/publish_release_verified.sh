#!/usr/bin/env bash
# Publish a GitHub Release only when every remote asset digest matches the
# locally built file. Prevents placeholder / truncated files in Releases.
set -euo pipefail

DIR="$1"
TAG="$2"
BODY_FILE="$3"

cd "$DIR"
declare -A expected
for file in *; do
  [ -f "$file" ] || continue
  expected["$file"]="sha256:$(sha256sum -- "$file" | cut -d' ' -f1)"
done

releases="repos/$GH_REPO/releases"
id=
max_attempts=4
for (( attempt=0; attempt<=max_attempts; attempt++ )); do
  if (( attempt )); then sleep "$((1 << attempt))"; fi
  if [[ -z "$id" ]]; then
    match=$(gh api --paginate "$releases?per_page=100" | \
      jq -r --arg tag "$TAG" '.[] | select(.tag_name == $tag) | .id') || continue
    if [[ -z "$match" ]]; then
      (( attempt < max_attempts )) || break
      match=$(gh api "$releases" -f tag_name="$TAG" -f name="$TAG" \
        -f body="$(cat "$BODY_FILE")" -F draft=true --jq '.id') || continue
    fi
    [[ "$match" =~ ^[0-9]+$ ]] || exit 1
    id=$match
  fi

  info=$(gh api "$releases/$id" --jq '[.tag_name, .draft] | @tsv') || continue
  IFS=$'\t' read -r tag draft <<< "$info"
  [[ "$tag" == "$TAG" ]] || exit 1
  assets=$(gh api --paginate "$releases/$id/assets?per_page=100" \
    --jq '.[] | [.name, .state, .digest] | @tsv') || continue
  declare -A remote=()
  while IFS=$'\t' read -r name state digest; do
    [[ -n "$name" ]] && remote["$name"]="$state:$digest"
  done <<< "$assets"

  missing=() replace=()
  for file in "${!expected[@]}"; do
    [[ "${remote[$file]:-}" == "uploaded:${expected[$file]}" ]] && continue
    if [[ -v "remote[$file]" ]]; then replace+=("$file"); else missing+=("$file"); fi
  done

  if (( ${#missing[@]} + ${#replace[@]} == 0 )); then
    echo "已验证 ${#expected[@]} 个发布文件的 SHA256 与构建产物一致"
    [[ "$draft" == false ]] && exit 0
    gh api -X PATCH "$releases/$id" -F draft=false --jq '.html_url' && exit 0
    continue
  fi
  [[ "$draft" == true && "$attempt" -lt "$max_attempts" ]] || break
  echo "第 $((attempt + 1)) 轮，待上传 ${#missing[@]} 个文件，待替换 ${#replace[@]} 个文件"
  if (( ${#missing[@]} )); then gh release upload "$TAG" "${missing[@]}" || continue; fi
  if (( ${#replace[@]} )); then gh release upload "$TAG" --clobber "${replace[@]}" || continue; fi
done
echo "::error::发布失败 $TAG"
exit 1
