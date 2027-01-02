#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  materialize_gw_template.sh \
    --case-dir <path> \
    --system-type <molecule|solid|2D> \
    [--needs-nscf <auto|true|false>] \
    [--needs-pyatb <auto|true|false>] \
    [--use-shrink-abfs <auto|true|false>] \
    [--otf-eps-cut <positive Ha/pair>] \
    [--enable-nscf-band-continuation <auto|true|false>] \
    [--leaf <route leaf>]

Behavior:
  - Materializes a GW case directory from the installed template assets
  - Hard-selects the dedicated molecular short-route template when the route is:
      molecule + no NSCF + no pyatb + no shrink
  - Falls back to the generic periodic GW baseline otherwise
  - With --otf-eps-cut, generate 2c-LRI ABFs in the periodic RI export instead of reading external ABFs
  - Keeps `output_gw_sigc_mat_rf` disabled by default
  - Enables `output_gw_sigc_mat_rf` only when explicit NSCF band continuation is requested
  - With --leaf, applies the preset of that route leaf (presets/<leaf>.yml): only the
    librpa.in / ABACUS INPUT keys that differ from the template, each with its reason
  - Writes the selected route to .oh-my-librpa-route.env inside the case dir

Safety:
  - The case directory must be new or empty
  - The script never overwrites a non-empty directory
EOF
}

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

lower() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]'
}

normalize_bool() {
  local raw="${1:-auto}"
  case "$(lower "$raw")" in
    auto|"") printf '%s\n' auto ;;
    true|t|1|yes|y) printf '%s\n' true ;;
    false|f|0|no|n) printf '%s\n' false ;;
    *) fail "unsupported boolean value: $raw" ;;
  esac
}

require_empty_case_dir() {
  local dir="$1"

  if [[ -e "$dir" && ! -d "$dir" ]]; then
    fail "case path exists and is not a directory: $dir"
  fi

  mkdir -p "$dir"

  if find "$dir" -mindepth 1 -print -quit | grep -q .; then
    fail "case directory must be empty: $dir"
  fi
}

copy_dir_contents() {
  local src="$1"
  local dest="$2"

  mkdir -p "$dest"
  cp -R "$src/." "$dest/"
}

set_librpa_bool() {
  local file="$1"
  local key="$2"
  local raw_value="$3"
  local normalized=""
  local tmp_file=""

  [[ -f "$file" ]] || fail "librpa input file not found: $file"

  case "$raw_value" in
    true) normalized="t" ;;
    false) normalized="f" ;;
    *) fail "unsupported librpa boolean value: $raw_value" ;;
  esac

  tmp_file="$(mktemp)"
  awk -v key="$key" -v normalized="$normalized" '
    BEGIN { replaced = 0 }
    $0 ~ "^[[:space:]]*" key "[[:space:]]*=" {
      print key " = " normalized
      replaced = 1
      next
    }
    { print }
    END {
      if (!replaced) {
        print key " = " normalized
      }
    }
  ' "$file" > "$tmp_file"
  mv "$tmp_file" "$file"
}

set_input_value() {
  # set or replace "key = value" in a key = value file (librpa.in); append if absent
  local file="$1"
  local key="$2"
  local value="$3"
  local tmp_file=""
  [[ -f "$file" ]] || return 0
  tmp_file="$(mktemp)"
  awk -v key="$key" -v line="$key = $value" '
    BEGIN { replaced = 0 }
    $0 ~ "^[[:space:]]*" key "[[:space:]]*=" { if (!replaced) { print line; replaced = 1 }; next }
    { print }
    END { if (!replaced) print line }
  ' "$file" > "$tmp_file"
  mv "$tmp_file" "$file"
}

set_abacus_value() {
  # set or replace "key value" in an ABACUS INPUT file (whitespace separated); append if absent
  local file="$1"
  local key="$2"
  local value="$3"
  local tmp_file=""
  [[ -f "$file" ]] || return 0
  tmp_file="$(mktemp)"
  awk -v key="$key" -v line="$key	$value" '
    BEGIN { replaced = 0 }
    $0 ~ "^[[:space:]]*" key "([[:space:]]|$)" { if (!replaced) { print line; replaced = 1 }; next }
    { print }
    END { if (!replaced) print line }
  ' "$file" > "$tmp_file"
  mv "$tmp_file" "$file"
}

remove_input_key() {
  local file="$1"
  local key="$2"
  local tmp_file=""
  [[ -f "$file" ]] || return 0
  tmp_file="$(mktemp)"
  awk -v key="$key" '$0 !~ "^[[:space:]]*" key "[[:space:]]*="' "$file" > "$tmp_file"
  mv "$tmp_file" "$file"
}

preset_section() {
  # flat entries of one section of a preset file, as "key<TAB>value" (map) or "-<TAB>key" (list)
  local file="$1"
  local section="$2"
  awk -v section="$section" '
    /^[A-Za-z_][A-Za-z0-9_-]*:/ { in_section = ($0 ~ "^" section ":"); next }
    in_section && /^  - [A-Za-z0-9_]+[[:space:]]*$/ { sub(/^  - /, "-\t"); print; next }
    in_section && /^  [A-Za-z0-9_]+: / { sub(/^  /, ""); sub(/: /, "\t"); print; next }
  ' "$file"
}

apply_leaf_preset() {
  local leaf="$1"
  local case_dir_arg="$2"
  local preset="$installed_root/presets/$leaf.yml"
  local base="" key="" value="" input=""
  if [[ ! -f "$preset" ]]; then
    fail "no preset for leaf '$leaf'; available: $(ls "$installed_root/presets" 2>/dev/null | sed 's/\.yml$//' | tr '\n' ' ')"
  fi
  base="$(awk -F': ' '/^base:/ { print $2; exit }' "$preset")"
  if [[ "$base" == "solid" && "$system_type" == "molecule" ]]; then
    fail "leaf '$leaf' builds on the solid template: materialize with --system-type solid or 2D"
  fi
  if [[ "$base" == "molecule" && "$system_type" != "molecule" ]]; then
    fail "leaf '$leaf' builds on the molecule template: materialize with --system-type molecule"
  fi
  if [[ "$base" == "none" ]]; then
    fail "leaf '$leaf' has no librpa.in preset; follow skills/$leaf/SKILL.md"
  fi
  while IFS=$'\t' read -r key value; do
    [[ -n "$key" ]] || continue
    if [[ "$key" == "-" ]]; then remove_input_key "$case_dir_arg/librpa.in" "$value"; fi
  done < <(preset_section "$preset" remove)
  while IFS=$'\t' read -r key value; do
    [[ -n "$key" ]] || continue
    set_input_value "$case_dir_arg/librpa.in" "$key" "$value"
  done < <(preset_section "$preset" librpa_in)
  while IFS=$'\t' read -r key value; do
    [[ -n "$key" ]] || continue
    for input in INPUT_scf INPUT_nscf INPUT; do
      set_abacus_value "$case_dir_arg/$input" "$key" "$value"
    done
  done < <(preset_section "$preset" abacus_input)
  route_note="$route_note Applied the $leaf preset."
}

overlay_route_files() {
  local route_dir="$1"
  local case_dir="$2"

  while IFS= read -r src; do
    local rel="${src#$route_dir/}"
    local dest_rel="$rel"
    if [[ "$dest_rel" == *.template ]]; then
      dest_rel="${dest_rel%.template}"
    fi

    local dest="$case_dir/$dest_rel"
    mkdir -p "$(dirname "$dest")"
    cp "$src" "$dest"

    if [[ "$dest" == *.sh ]]; then
      chmod +x "$dest"
    fi
  done < <(find "$route_dir" -type f | sort)
}

otf_eps_cut=""
case_dir=""
system_type=""
needs_nscf="auto"
needs_pyatb="auto"
use_shrink_abfs="auto"
enable_nscf_band_continuation="auto"
leaf=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --case-dir) case_dir="$2"; shift 2 ;;
    --system-type) system_type="$2"; shift 2 ;;
    --needs-nscf) needs_nscf="$2"; shift 2 ;;
    --needs-pyatb) needs_pyatb="$2"; shift 2 ;;
    --use-shrink-abfs) use_shrink_abfs="$2"; shift 2 ;;
    --otf-eps-cut)
      [[ $# -ge 2 && -n "$2" ]] || fail "missing --otf-eps-cut value"
      otf_eps_cut="$2"; shift 2 ;;
    --enable-nscf-band-continuation) enable_nscf_band_continuation="$2"; shift 2 ;;
    --leaf) leaf="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

[[ -n "$case_dir" ]] || fail "missing required argument: --case-dir"
[[ -n "$system_type" ]] || fail "missing required argument: --system-type"

system_type_raw="$system_type"
case "$(lower "$system_type")" in
  molecule) system_type="molecule" ;;
  solid) system_type="solid" ;;
  2d) system_type="2D" ;;
  *) fail "unsupported system type: $system_type_raw" ;;
esac

needs_nscf="$(normalize_bool "$needs_nscf")"
needs_pyatb="$(normalize_bool "$needs_pyatb")"
use_shrink_abfs="$(normalize_bool "$use_shrink_abfs")"
enable_nscf_band_continuation="$(normalize_bool "$enable_nscf_band_continuation")"

if [[ -n "$otf_eps_cut" ]]; then
  [[ "$system_type" != molecule ]] || fail "--otf-eps-cut requires a periodic template"
  [[ "$otf_eps_cut" =~ ^[+]?([0-9]+([.][0-9]*)?|[.][0-9]+)([Ee][-+]?[0-9]+)?$ ]] &&
    LC_ALL=C awk -v e="$otf_eps_cut" 'BEGIN { exit !(e+0 > 0 && e+0 <= 1.7976931348623157e308) }' ||
    fail "--otf-eps-cut must be finite and positive (Ha/pair)"
fi

if [[ "$system_type" == "molecule" ]]; then
  [[ "$needs_nscf" == auto ]] && needs_nscf=false
  [[ "$needs_pyatb" == auto ]] && needs_pyatb=false
  [[ "$use_shrink_abfs" == auto ]] && use_shrink_abfs=false
else
  [[ "$needs_nscf" == auto ]] && needs_nscf=true
  [[ "$needs_pyatb" == auto ]] && needs_pyatb=true
  [[ "$use_shrink_abfs" == auto ]] && use_shrink_abfs=true
fi

[[ "$enable_nscf_band_continuation" == auto ]] && enable_nscf_band_continuation=false

if [[ "$enable_nscf_band_continuation" == true && "$needs_nscf" != true ]]; then
  fail "NSCF band continuation requires an NSCF-enabled GW route"
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
installed_root="$(cd "$script_dir/.." && pwd)"
templates_root="$installed_root/templates/abacus-librpa-gw"
base_template="$templates_root/template"

[[ -d "$base_template" ]] || fail "base GW template directory not found: $base_template"

route_id="gw-generic-periodic-baseline"
reference_template="$base_template"
route_note="Materialized the generic periodic GW baseline."
route_dir=""

if [[ "$system_type" == "molecule" && "$needs_nscf" == false && "$needs_pyatb" == false && "$use_shrink_abfs" == false ]]; then
  route_id="molecule-gw-no-nscf-no-pyatb-no-shrink"
  route_dir="$templates_root/routes/$route_id"
  [[ -d "$route_dir" ]] || fail "dedicated molecular GW route template not found: $route_dir"
  reference_template="$route_dir"
  route_note="Materialized the dedicated molecular GW short route."
fi

require_empty_case_dir "$case_dir"
copy_dir_contents "$base_template" "$case_dir"

if [[ -n "$route_dir" ]]; then
  overlay_route_files "$route_dir" "$case_dir"
fi

set_librpa_bool "$case_dir/librpa.in" "output_gw_sigc_mat_rf" "$enable_nscf_band_continuation"

if [[ "$route_id" == "molecule-gw-no-nscf-no-pyatb-no-shrink" ]]; then
  rm -f \
    "$case_dir/INPUT_nscf" \
    "$case_dir/KPT_nscf" \
    "$case_dir/get_diel.py" \
    "$case_dir/perform.sh" \
    "$case_dir/preprocess_abacus_for_librpa_band.py"

  if [[ -f "$case_dir/INPUT_scf" ]]; then
    cp "$case_dir/INPUT_scf" "$case_dir/INPUT"
  fi
  if [[ -f "$case_dir/KPT_scf" ]]; then
    cp "$case_dir/KPT_scf" "$case_dir/KPT"
  fi
fi

if [[ -n "$leaf" ]]; then
  apply_leaf_preset "$leaf" "$case_dir"
fi

if [[ -n "$otf_eps_cut" ]]; then
  # Only touch the new periodic template. The path NSCF does not export RI.
  scf="$case_dir/INPUT_scf"
  awk '/^ABFS_ORBITAL[[:space:]]*$/ { skip=1; next }
       skip && /^[A-Z_]+[[:space:]]*$/ { skip=0 }
       !skip' "$case_dir/STRU" > "$case_dir/STRU.otf"
  mv "$case_dir/STRU.otf" "$case_dir/STRU"
  set_abacus_value "$scf" exx_abfs_mode otf_2c_lri
  set_abacus_value "$scf" exx_otf_eps_cut "$otf_eps_cut"
  set_abacus_value "$scf" exx_otf_out_abfs 1
  set_librpa_bool "$case_dir/librpa.in" use_shrink_abfs "$use_shrink_abfs"
  set_librpa_bool "$case_dir/librpa.in" use_shrink_chi "$use_shrink_abfs"
  if [[ "$use_shrink_abfs" == false ]]; then
    set_abacus_value "$scf" shrink_abfs_pca_thr -1
    awk '$1 != "shrink_lu_inv_thr"' "$scf" > "$scf.otf"
    mv "$scf.otf" "$scf"
  fi
  route_note="$route_note OTF 2c-LRI at $otf_eps_cut Ha/pair."
fi

metadata_file="$case_dir/.oh-my-librpa-route.env"
workflow_helper_bundle='get_diel.py;perform.sh;preprocess_abacus_for_librpa_band.py;run_abacus.sh;output_librpa.py;plot_gw_band_paper.py'
{
  printf 'OH_MY_LIBRPA_MODE=%q\n' 'gw'
  printf 'OH_MY_LIBRPA_ROUTE_ID=%q\n' "$route_id"
  printf 'OH_MY_LIBRPA_SYSTEM_TYPE=%q\n' "$system_type"
  printf 'OH_MY_LIBRPA_NEEDS_NSCF=%q\n' "$needs_nscf"
  printf 'OH_MY_LIBRPA_NEEDS_PYATB=%q\n' "$needs_pyatb"
  printf 'OH_MY_LIBRPA_USE_SHRINK_ABFS=%q\n' "$use_shrink_abfs"
  if [[ -n "$otf_eps_cut" ]]; then
    printf 'OH_MY_LIBRPA_OTF_EPS_CUT=%q\n' "$otf_eps_cut"
  fi
  printf 'OH_MY_LIBRPA_ENABLE_NSCF_BAND_CONTINUATION=%q\n' "$enable_nscf_band_continuation"
  printf 'OH_MY_LIBRPA_REFERENCE_TEMPLATE=%q\n' "$reference_template"
  printf 'OH_MY_LIBRPA_WORKFLOW_HELPER_BUNDLE=%q\n' "$workflow_helper_bundle"
  printf 'OH_MY_LIBRPA_LEAF=%q\n' "$leaf"
  printf 'OH_MY_LIBRPA_ROUTE_NOTE=%q\n' "$route_note"
} > "$metadata_file"

cat <<EOF
ROUTE_ID=$route_id
SYSTEM_TYPE=$system_type
NEEDS_NSCF=$needs_nscf
NEEDS_PYATB=$needs_pyatb
USE_SHRINK_ABFS=$use_shrink_abfs
ENABLE_NSCF_BAND_CONTINUATION=$enable_nscf_band_continuation
REFERENCE_TEMPLATE=$reference_template
LEAF=$leaf
CASE_DIR=$case_dir
NOTE=$route_note
EOF
