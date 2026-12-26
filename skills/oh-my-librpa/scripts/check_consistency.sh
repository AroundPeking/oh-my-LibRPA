#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  check_consistency.sh <case_dir> [--mode <auto|gw|rpa|qsgw|crpa>] [--system-type <auto|molecule|solid|2D>]

Behavior:
  - Validates only the files required by the selected route
  - Infers `mode` from `librpa.in: task` when `--mode auto`
  - Infers `system_type` from KPT files when `--system-type auto`
  - For QSGW and cRPA also run the task audit in scripts/verify_librpa_input.py
EOF
}

note_pass() {
  echo "PASS: $*"
  pass_count=$((pass_count + 1))
}

note_warn() {
  echo "WARN: $*"
  warn_count=$((warn_count + 1))
}

note_fail() {
  echo "FAIL: $*" >&2
  fail_count=$((fail_count + 1))
}

get_value() {
  local file="$1"
  local key="$2"
  awk -v k="$key" '
    BEGIN { IGNORECASE = 1 }
    {
      line = $0
      gsub(/^[ \t]+/, "", line)
      if (line ~ ("^" k "([ \t=]|$)")) {
        value = line
        sub("^" k "[ \t]*=?[ \t]*", "", value)
        gsub(/[ \t]+$/, "", value)
        print value
      }
    }
  ' "$file" | tail -n 1
}

lower() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]'
}

trim() {
  printf '%s' "$1" | awk '{ gsub(/^[ \t]+|[ \t]+$/, "", $0); print }'
}

detect_kpt_triplet() {
  local file="$1"
  [[ -f "$file" ]] || return 1
  awk '
    /^[[:space:]]*#/ { next }
    NF >= 3 && $1 ~ /^[-+0-9.]+$/ && $2 ~ /^[-+0-9.]+$/ && $3 ~ /^[-+0-9.]+$/ {
      print $1 " " $2 " " $3
      exit
    }
  ' "$file"
}

has_key_value() {
  local file="$1"
  local key="$2"
  local expected="$3"
  local value
  value="$(trim "$(get_value "$file" "$key" || true)")"
  [[ "$value" == "$expected" ]]
}

has_symmetry_key_value() {
  local file="$1"
  local scope="$2"
  local expected="$3"
  local key="use_symmetry_${scope}"
  has_key_value "$file" "$key" "$expected"
}

has_active_key() {
  local file="$1"
  local key="$2"
  grep -qiE "^[[:space:]]*${key}([[:space:]=]|$)" "$file"
}

case_has_matching_files() {
  local root="$1"
  local pattern="$2"
  find "$root" -maxdepth 1 -type f -name "$pattern" | grep -q .
}

extract_stru_section_entries() {
  local file="$1"
  local section="$2"
  awk -v section="$section" '
    function trim_text(s) {
      gsub(/^[ \t]+|[ \t]+$/, "", s)
      return s
    }
    {
      line = $0
      sub(/#.*/, "", line)
      sub(/\/\/.*/, "", line)
      line = trim_text(line)
      if (capture) {
        if (line == "") {
          exit
        }
        if (line ~ /^[A-Z][A-Z0-9_]*$/) {
          exit
        }
        print line
      } else if (line == section) {
        capture = 1
      }
    }
  ' "$file"
}

resolve_case_path() {
  local root="$1"
  local entry="$2"
  if [[ "$entry" = /* ]]; then
    printf '%s\n' "$entry"
  else
    printf '%s\n' "$root/$entry"
  fi
}

extract_header_value() {
  local file="$1"
  local prefix="$2"
  awk -v prefix="$prefix" '
    function trim_text(s) {
      gsub(/^[ \t]+|[ \t]+$/, "", s)
      return s
    }
    {
      line = trim_text($0)
      if (index(line, prefix) == 1) {
        value = line
        sub("^" prefix "[ \t]*", "", value)
        print trim_text(value)
        exit
      }
    }
  ' "$file"
}

extract_header_count() {
  local file="$1"
  local label="$2"
  awk -v label="$label" '
    function trim_text(s) {
      gsub(/^[ \t]+|[ \t]+$/, "", s)
      return s
    }
    {
      line = trim_text($0)
      if (line ~ ("^Number of " label "(-->)?")) {
        print $NF
        exit
      }
    }
  ' "$file"
}

float_equal() {
  local left="$1"
  local right="$2"
  local tol="${3:-1e-6}"
  awk -v left="$left" -v right="$right" -v tol="$tol" '
    BEGIN {
      diff = left - right
      if (diff < 0) {
        diff = -diff
      }
      exit !(diff <= tol)
    }
  '
}

validate_abfs_assets() {
  local stru_file="$1"
  local root_dir="$2"

  local -a species_order=()
  local -a orb_entries=()
  local -a abfs_entries=()
  local idx=0

  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    species_order+=("$line")
  done < <(extract_stru_section_entries "$stru_file" "ATOMIC_SPECIES" | awk '{ print $1 }')

  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    orb_entries+=("$line")
  done < <(extract_stru_section_entries "$stru_file" "NUMERICAL_ORBITAL")

  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    abfs_entries+=("$line")
  done < <(extract_stru_section_entries "$stru_file" "ABFS_ORBITAL")

  if [[ "${#species_order[@]}" -eq 0 ]]; then
    note_fail "Could not parse ATOMIC_SPECIES from STRU while validating ABFS assets"
    return
  fi

  if [[ "${#orb_entries[@]}" -ne "${#species_order[@]}" ]]; then
    note_fail "NUMERICAL_ORBITAL count (${#orb_entries[@]}) does not match ATOMIC_SPECIES count (${#species_order[@]})"
    return
  fi

  if [[ "${#abfs_entries[@]}" -ne "${#species_order[@]}" ]]; then
    note_fail "ABFS_ORBITAL count (${#abfs_entries[@]}) does not match ATOMIC_SPECIES count (${#species_order[@]})"
    return
  fi

  for idx in "${!species_order[@]}"; do
    local species="${species_order[$idx]}"
    local orb_path
    local abfs_path
    local orb_element
    local abfs_element
    local orb_radius
    local abfs_radius
    local orb_f
    local abfs_f
    local abfs_g

    orb_path="$(resolve_case_path "$root_dir" "${orb_entries[$idx]}")"
    abfs_path="$(resolve_case_path "$root_dir" "${abfs_entries[$idx]}")"

    if [[ ! -f "$orb_path" ]]; then
      note_fail "Missing NUMERICAL_ORBITAL file for $species: $orb_path"
      continue
    fi
    if [[ ! -f "$abfs_path" ]]; then
      note_fail "Missing ABFS_ORBITAL file for $species: $abfs_path"
      continue
    fi

    orb_element="$(extract_header_value "$orb_path" "Element" || true)"
    abfs_element="$(extract_header_value "$abfs_path" "Element" || true)"
    if [[ -n "$orb_element" && "$orb_element" != "$species" ]]; then
      note_fail "NUMERICAL_ORBITAL element mismatch for $species: header says $orb_element in $(basename "$orb_path")"
    fi
    if [[ -n "$abfs_element" && "$abfs_element" != "$species" ]]; then
      note_fail "ABFS_ORBITAL element mismatch for $species: header says $abfs_element in $(basename "$abfs_path")"
    fi

    orb_radius="$(extract_header_value "$orb_path" "Radius Cutoff(a.u.)" || true)"
    abfs_radius="$(extract_header_value "$abfs_path" "Radius Cutoff(a.u.)" || true)"
    if [[ -n "$orb_radius" && -n "$abfs_radius" ]]; then
      if float_equal "$orb_radius" "$abfs_radius" 1e-6; then
        note_pass "ABFS radius matches NUMERICAL_ORBITAL for $species: $abfs_radius a.u."
      else
        note_fail "ABFS radius mismatch for $species: orb=$orb_radius a.u. abfs=$abfs_radius a.u."
      fi
    else
      note_warn "Could not read both orbital radii for $species while validating ABFS assets"
    fi

    orb_f="$(extract_header_count "$orb_path" "Forbital" || true)"
    abfs_f="$(extract_header_count "$abfs_path" "Forbital" || true)"
    abfs_g="$(extract_header_count "$abfs_path" "Gorbital" || true)"
    if [[ "$orb_f" =~ ^[0-9]+$ ]] && (( orb_f > 0 )); then
      if [[ "$abfs_f" =~ ^[0-9]+$ ]] && (( abfs_f > 0 )); then
        note_pass "ABFS keeps nonzero f channel for $species"
      else
        note_fail "ABFS is missing a nonzero f channel for $species even though the paired orbital contains f"
      fi

      if [[ "$abfs_g" =~ ^[0-9]+$ ]] && (( abfs_g > 0 )); then
        note_pass "ABFS keeps nonzero g channel for $species"
      else
        note_fail "ABFS is missing a nonzero g channel for $species even though the paired orbital contains f"
      fi
    fi
  done
}

case_dir=""
mode="auto"
system_type="auto"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) mode="$2"; shift 2 ;;
    --system-type) system_type="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    --*)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      if [[ -z "$case_dir" ]]; then
        case_dir="$1"
        shift
      else
        echo "Unexpected positional argument: $1" >&2
        usage >&2
        exit 2
      fi
      ;;
  esac
done

if [[ -z "$case_dir" ]]; then
  usage >&2
  exit 2
fi

scf="$case_dir/INPUT_scf"
nscf="$case_dir/INPUT_nscf"
librpa="$case_dir/librpa.in"
stru="$case_dir/STRU"
kpt="$case_dir/KPT"
kpt_scf="$case_dir/KPT_scf"
kpt_nscf="$case_dir/KPT_nscf"
input_main="$case_dir/INPUT"

pass_count=0
warn_count=0
fail_count=0

[[ -f "$scf" ]] || note_fail "Missing file: $scf"
[[ -f "$librpa" ]] || note_fail "Missing file: $librpa"

if [[ ! -f "$scf" || ! -f "$librpa" ]]; then
  echo "SUMMARY: pass=$pass_count warn=$warn_count fail=$fail_count"
  exit 1
fi

task_value="$(lower "$(trim "$(get_value "$librpa" "task" || true)")")"

resolved_mode="$mode"
if [[ "$resolved_mode" == "auto" ]]; then
  case "$task_value" in
    g0w0|g0w0_band) resolved_mode="gw" ;;
    rpa) resolved_mode="rpa" ;;
    qsgw|crpa) resolved_mode="$task_value" ;;
    *) resolved_mode="unknown" ;;
  esac
fi

resolved_system_type="$system_type"
if [[ "$resolved_system_type" == "auto" ]]; then
  triplet="$(detect_kpt_triplet "$kpt" || detect_kpt_triplet "$kpt_scf" || true)"
  if [[ "$triplet" == "1 1 1" ]]; then
    resolved_system_type="molecule"
  elif [[ -f "$kpt_nscf" || -f "$nscf" ]]; then
    resolved_system_type="solid"
  else
    resolved_system_type="unknown"
  fi
fi

echo "INFO: mode=$resolved_mode system_type=$resolved_system_type"

replicated=false
if [[ "$task_value" == qsgw || "$task_value" == crpa ]] ||
   grep -qiE '^[[:space:]]*crpa_enabled[[:space:]]*=[[:space:]]*(t(rue)?|1|yes|on|\.true\.)([[:space:]]|$)' "$librpa"; then
  replicated=true
  if ! grep -qiE '^[[:space:]]*use_kpara_scf_eigvec[[:space:]]*=[[:space:]]*(f(alse)?|0|no|off|\.false\.)([[:space:]]|$)' "$librpa"; then
    note_fail "QSGW and cRPA require replicated states (use_kpara_scf_eigvec = f)"
  fi
fi

if [[ "$resolved_mode" == "gw" ]]; then
  for input_file in "$scf" "$nscf" "$input_main"; do
    [[ -f "$input_file" ]] || continue

    if has_key_value "$input_file" "latname" "user_defined_lattice"; then
      note_pass "$(basename "$input_file") keeps latname = user_defined_lattice"
    else
      note_warn "$(basename "$input_file") does not set latname = user_defined_lattice; only required when the route explicitly depends on that merged-branch lattice handling"
    fi

    if grep -qiE '^[[:space:]]*exx_use_ewald([[:space:]]|$)' "$input_file"; then
      note_fail "$(basename "$input_file") still contains deprecated key exx_use_ewald"
    fi

    if grep -qiE '^[[:space:]]*cs_inv_thr([[:space:]]|$)' "$input_file"; then
      note_fail "$(basename "$input_file") still contains deprecated key cs_inv_thr; use exx_cs_inv_thr"
    fi

    if grep -qiE '^[[:space:]]*exx_spencer_type([[:space:]=]|$)' "$input_file"; then
      note_fail "$(basename "$input_file") still contains deprecated key exx_spencer_type"
    fi

    if grep -qiE '^[[:space:]]*out_bandgap([[:space:]=]|$)' "$input_file"; then
      note_fail "$(basename "$input_file") still contains invalid key out_bandgap"
    fi

    if has_key_value "$input_file" "rpa" "1"; then
      if has_key_value "$input_file" "exx_singularity_correction" "massidda"; then
        note_pass "$(basename "$input_file") keeps exx_singularity_correction = massidda for rpa 1"
      else
        note_fail "$(basename "$input_file") sets rpa 1 but is missing 'exx_singularity_correction massidda'"
      fi
    fi
  done

  helper_get_diel="$case_dir/get_diel.py"
  helper_output_librpa="$case_dir/output_librpa.py"
  helper_perform="$case_dir/perform.sh"
  if [[ -f "$helper_get_diel" ]]; then
    if grep -q "E_FERMI" "$helper_get_diel" && grep -q "EFERMI" "$helper_get_diel"; then
      note_pass "get_diel.py accepts both E_FERMI and legacy EFERMI"
    else
      note_fail "get_diel.py should accept both E_FERMI and legacy EFERMI for the merged ABACUS branch"
    fi
  fi

  if [[ -f "$helper_get_diel" || -f "$helper_perform" ]]; then
    if [[ -f "$helper_output_librpa" ]]; then
      note_pass "GW helper quartet includes output_librpa.py"
    else
      note_fail "GW periodic helper bundle is incomplete: get_diel.py/perform.sh requires output_librpa.py in the same case directory"
    fi
  fi

  helper_preprocess="$case_dir/preprocess_abacus_for_librpa_band.py"
  if [[ -f "$helper_preprocess" ]]; then
    if grep -q "resolve_wfc_file" "$helper_preprocess" && grep -q "KPT.info" "$helper_preprocess" && grep -q "wfk" "$helper_preprocess"; then
      note_pass "preprocess_abacus_for_librpa_band.py matches the merged-branch wavefunction output conventions"
    else
      note_fail "preprocess_abacus_for_librpa_band.py should resolve the merged-branch wavefunction filename variants"
    fi
  fi

  if has_key_value "$scf" "out_librpa_reader_version" "1"; then
    note_pass "INPUT_scf enables ABACUS LibRPA reader-v1 producer output"
  else
    note_fail "GW route requires 'out_librpa_reader_version 1' in INPUT_scf for ABACUS master_ghj reader-v1 outputs"
  fi

  if has_key_value "$librpa" "version_coul_reader" "1" && has_key_value "$librpa" "version_lri_reader" "1"; then
    note_pass "librpa.in selects reader-v1 for Coulomb and LRI data"
  else
    note_fail "GW route requires version_coul_reader = 1 and version_lri_reader = 1 in librpa.in"
  fi

  if has_key_value "$librpa" "prefix_coul_full" "v1_coulomb_full_iq_" \
     && has_key_value "$librpa" "prefix_coul_cut" "v1_coulomb_cut_iq_" \
     && has_key_value "$librpa" "prefix_lri_coeff" "v1_Cs_data_"; then
    note_pass "librpa.in uses ABACUS reader-v1 file prefixes"
  else
    note_fail "GW route requires prefix_coul_full = v1_coulomb_full_iq_, prefix_coul_cut = v1_coulomb_cut_iq_, and prefix_lri_coeff = v1_Cs_data_"
  fi

  if ! grep -qiE '^[[:space:]]*use_shrink_abfs[[:space:]]*=[[:space:]]*t(rue)?([[:space:]]|$)' "$librpa" \
     || { has_key_value "$librpa" "prefix_lri_coeff_shrink" "v1_Cs_shrinked_data_" \
          && has_key_value "$librpa" "prefix_shrink_sinvS" "v1_shrink_sinvS_" \
          && has_key_value "$librpa" "fn_basis_wfc" "basis_wfc_out" \
          && has_key_value "$librpa" "fn_basis_aux" "basis_aux_out" \
          && has_key_value "$librpa" "fn_basis_aux_shrink" "basis_aux_shrink_out"; }; then
    note_pass "librpa.in keeps reader-v1 shrink prefixes and split-basis filenames synchronized"
  else
    note_fail "GW shrink route requires prefix_lri_coeff_shrink = v1_Cs_shrinked_data_, prefix_shrink_sinvS = v1_shrink_sinvS_, fn_basis_wfc = basis_wfc_out, fn_basis_aux = basis_aux_out, and fn_basis_aux_shrink = basis_aux_shrink_out with ABACUS reader-v1 outputs"
  fi

  # LibRPA master_ghj (driver/inputfile.cpp): these keys were removed and abort the
  # run at parse time; use_cholesky_gw_wc is not read at all (matrix routing is automatic).
  for retired_key in use_scalapack_gw_wc use_scalapack_ecrpa use_elpa_sqrt_coulomb use_cholesky_gw_wc g0w0_headwing_velocity use_pyatb; do
    if grep -qiE "^[[:space:]]*${retired_key}[[:space:]]*=" "$librpa"; then
      note_fail "librpa.in still carries '${retired_key}': LibRPA master_ghj rejects or ignores it (matrix routing / velocity source is selected automatically)"
    fi
  done
  if has_key_value "$librpa" "eigensolver_method" "elpa"; then
    note_pass "librpa.in sets eigensolver_method = elpa"
  else
    note_warn "eigensolver_method is not elpa; LibRPA master_ghj defaults to scalapack (use_elpa_sqrt_coulomb was removed)"
  fi

  if [[ "$replicated" == true ]]; then
    note_warn "Coupled cRPA also needs the task audit in scripts/verify_librpa_input.py"
  elif has_key_value "$librpa" "use_kpara_scf_eigvec" "t"; then
    note_pass "librpa.in enables use_kpara_scf_eigvec = t"
  else
    note_fail "GW route requires use_kpara_scf_eigvec = t for the ABACUS reader-v1 eigenvector path"
  fi

  if has_key_value "$librpa" "libri_chi0_collect_max_bytes" "2147483648"; then
    note_pass "librpa.in sets libri_chi0_collect_max_bytes = 2147483648"
  else
    note_fail "GW route requires libri_chi0_collect_max_bytes = 2147483648 by default"
  fi
fi

case "$resolved_mode" in
  gw)
    case "$task_value" in
      g0w0) note_pass "librpa.in uses the current task = g0w0 spelling" ;;
      g0w0_band) note_warn "task = g0w0_band is deprecated in LibRPA 0.7.0; replace it with task = g0w0" ;;
      *) note_fail "GW route expects 'task = g0w0' in librpa.in" ;;
    esac
    ;;
  rpa)
    [[ "$task_value" == "rpa" ]] || note_fail "RPA route expects 'task = rpa' in librpa.in"
    ;;
  qsgw|crpa)
    [[ "$task_value" == "$resolved_mode" ]] || note_fail "Expected task = $resolved_mode"
    note_warn "Shared checks only. Run scripts/verify_librpa_input.py and the $resolved_mode task checks."
    ;;
  *)
    note_warn "Could not infer workflow mode from librpa.in; pass --mode explicitly if needed"
    ;;
esac

if grep -qiE '^[[:space:]]*(use_input_(exx|gw|rpa)_symmetry|use_abacus_(exx|gw|rpa)_symmetry)[[:space:]]*=' "$librpa"; then
  note_fail "librpa.in contains obsolete OML symmetry keys; use use_symmetry_exx, use_symmetry_gw, or use_symmetry_rpa"
fi

needs_periodic_gw_route=0
if [[ "$resolved_mode" == "gw" && "$resolved_system_type" != "molecule" ]]; then
  needs_periodic_gw_route=1
fi

if [[ "$needs_periodic_gw_route" -eq 1 ]]; then
  [[ -f "$nscf" ]] || note_fail "GW periodic route requires INPUT_nscf"
  [[ -f "$kpt_nscf" ]] || note_fail "GW periodic route requires KPT_nscf"
else
  [[ -f "$nscf" ]] || note_warn "INPUT_nscf not present; this is fine for RPA and molecular GW routes"
fi

nb_scf="$(trim "$(get_value "$scf" "nbands" || true)")"
nb_nscf=""
if [[ -f "$nscf" ]]; then
  nb_nscf="$(trim "$(get_value "$nscf" "nbands" || true)")"
fi
if [[ "$needs_periodic_gw_route" -eq 1 ]]; then
  if [[ -z "$nb_scf" || -z "$nb_nscf" ]]; then
    note_fail "GW periodic route requires nbands in both INPUT_scf and INPUT_nscf"
  elif [[ "$nb_scf" != "$nb_nscf" ]]; then
    note_fail "nbands mismatch: SCF=$nb_scf NSCF=$nb_nscf"
  else
    note_pass "nbands consistent across SCF and NSCF: $nb_scf"
  fi
elif [[ -n "$nb_scf" ]]; then
  note_pass "INPUT_scf defines nbands: $nb_scf"
else
  note_warn "nbands not found in INPUT_scf"
fi

nfreq="$(trim "$(get_value "$librpa" "nfreq" || true)")"
tfgrids_type="$(trim "$(get_value "$librpa" "tfgrids_type" || true)")"
legacy_tfgrid_type="$(trim "$(get_value "$librpa" "tfgrid_type" || true)")"
if [[ -n "$legacy_tfgrid_type" ]]; then
  note_fail "librpa.in uses obsolete singular key tfgrid_type; replace it with tfgrids_type"
fi
if [[ -z "$tfgrids_type" ]]; then
  tfgrids_type="minimax"
fi
if [[ -z "$nfreq" ]]; then
  note_warn "nfreq not found in librpa.in"
elif [[ "$tfgrids_type" == "minimax" ]] && [[ "$nfreq" =~ ^[0-9]+$ ]] && (( nfreq < 6 )); then
  note_fail "tfgrids_type=minimax requires nfreq>=6 in LibRPA; nfreq=$nfreq is only acceptable with an explicit non-minimax grid such as evenspaced_tf"
elif [[ "$nfreq" == "16" ]]; then
  note_pass "nfreq=16 OML default"
else
  note_warn "nfreq=$nfreq (OML default is 16; keep another value only when the user asked for it)"
fi

otf=false
if grep -qiE '^[[:space:]]*exx_abfs_mode[[:space:]]+otf_2c_lri([[:space:]]|$)' "$scf"; then
  otf=true
  if ! LC_ALL=C awk '
    function finite(x) {
      return x ~ /^[-+]?([0-9]+([.][0-9]*)?|[.][0-9]+)([Ee][-+]?[0-9]+)?$/ &&
             x+0 >= -1.7976931348623157e308 && x+0 <= 1.7976931348623157e308
    }
    { sub(/#.*/, ""); key=tolower($1) }
    key=="exx_abfs_mode" { modes++ }
    key=="exx_otf_eps_cut" { cuts++; positive=(NF==2 && finite($2) && $2+0 > 0) }
    key=="shrink_abfs_pca_thr" { thresholds++; valid=(NF==2 && finite($2)) }
    END { exit !(modes==1 && cuts==1 && positive && (!thresholds || (thresholds==1 && valid))) }
  ' "$scf"; then
    note_fail "check OTF definitions, positive exx_otf_eps_cut (Ha/pair) and finite shrink_abfs_pca_thr"
  fi
  stru_name="$(get_value "$scf" stru_file | awk '{print $1}')"
  if [[ -n "$stru_name" ]]; then
    if [[ "$stru_name" == /* ]]; then stru="$stru_name"; else stru="$case_dir/$stru_name"; fi
  fi
  if [[ ! -f "$stru" ]] || ! has_active_key "$stru" NUMERICAL_ORBITAL; then
    note_fail "OTF requires STRU with physical NUMERICAL_ORBITAL entries"
  elif has_active_key "$stru" ABFS_ORBITAL; then
    note_fail "otf_2c_lri would add external ABFS_ORBITAL files to generated functions"
  else
    note_pass "OTF generates auxiliary functions without external ABFS_ORBITAL"
  fi
fi

if grep -qiE '^[[:space:]]*use_shrink_abfs[[:space:]]*=[[:space:]]*t(rue)?([[:space:]]|$)' "$librpa"; then
  for key in rpa exx_pca_threshold shrink_abfs_pca_thr shrink_lu_inv_thr exx_cs_inv_thr; do
    if [[ "$otf" == true && "$key" == exx_pca_threshold ]]; then continue; fi
    if grep -qiE "^${key}[[:space:]]+" "$scf"; then
      note_pass "shrink companion key present in INPUT_scf: $key"
    else
      note_fail "use_shrink_abfs=t but missing $key in INPUT_scf"
    fi
  done

  val_exx="$(trim "$(get_value "$scf" "exx_pca_threshold" || true)")"
  val_lu="$(trim "$(get_value "$scf" "shrink_lu_inv_thr" || true)")"
  val_cs="$(trim "$(get_value "$scf" "exx_cs_inv_thr" || true)")"
  [[ "$otf" == true || "$val_exx" == "10" ]] || note_warn "exx_pca_threshold=$val_exx (common default: 10)"
  [[ "$val_lu" == "1e-3" ]] || note_warn "shrink_lu_inv_thr=$val_lu (common default: 1e-3)"
  [[ "$val_cs" == "1e-5" ]] || note_warn "exx_cs_inv_thr=$val_cs (common default: 1e-5)"

  if [[ "$otf" == true ]]; then
    if ! LC_ALL=C awk 'tolower($1)=="shrink_abfs_pca_thr" && $2+0 >= 0 { ok=1 } END { exit !ok }' "$scf"; then
      note_fail "use_shrink_abfs=t requires shrink_abfs_pca_thr >= 0"
    fi
  elif [[ -f "$stru" ]]; then
    if grep -qiE '^[[:space:]]*ABFS_ORBITAL([[:space:]]|$)' "$stru"; then
      note_pass "STRU contains ABFS_ORBITAL for shrink route"
      validate_abfs_assets "$stru" "$case_dir"
    else
      note_fail "use_shrink_abfs=t but STRU is missing ABFS_ORBITAL"
    fi
  else
    note_warn "STRU not found; could not verify ABFS_ORBITAL for shrink route"
  fi

  if has_active_key "$scf" "shrink_abfs_pca_thr" || has_active_key "$scf" "shrink_lu_inv_thr" \
     || case_has_matching_files "$case_dir" 'shrink_sinvS_*' \
     || case_has_matching_files "$case_dir" 'Cs_shrinked_data_*' \
     || case_has_matching_files "$case_dir" 'v1_shrink_sinvS_*' \
     || case_has_matching_files "$case_dir" 'v1_Cs_shrinked_data_*'; then
    note_pass "ABACUS-side bundle shows shrink markers/artifacts consistent with use_shrink_abfs=t"
  else
    note_fail "use_shrink_abfs=t but the bundle does not show shrink markers/artifacts from ABACUS"
  fi
elif grep -qiE '^[[:space:]]*use_shrink_abfs[[:space:]]*=[[:space:]]*f(alse)?([[:space:]]|$)' "$librpa"; then
  if [[ "$otf" == true ]]; then
    if ! LC_ALL=C awk 'tolower($1)=="shrink_abfs_pca_thr" && $2+0 >= 0 { exit 1 }' "$scf"; then
      note_fail "use_shrink_abfs=f requires a negative or omitted shrink_abfs_pca_thr"
    fi
    if ! grep -qiE '^[[:space:]]*use_shrink_chi[[:space:]]*=[[:space:]]*f(alse)?([[:space:]]|$)' "$librpa"; then
      note_fail "unshrunk OTF requires use_shrink_chi = f"
    fi
  elif has_active_key "$scf" "shrink_abfs_pca_thr"; then
    note_fail "use_shrink_abfs=f but INPUT_scf still contains shrink_abfs_pca_thr"
  else
    note_pass "no-shrink lane keeps shrink_abfs_pca_thr out of INPUT_scf"
  fi

  if has_active_key "$scf" "shrink_lu_inv_thr"; then
    note_fail "use_shrink_abfs=f but INPUT_scf still contains shrink_lu_inv_thr"
  else
    note_pass "no-shrink lane keeps shrink_lu_inv_thr out of INPUT_scf"
  fi

  if case_has_matching_files "$case_dir" 'shrink_sinvS_*' \
     || case_has_matching_files "$case_dir" 'Cs_shrinked_data_*' \
     || case_has_matching_files "$case_dir" 'v1_shrink_sinvS_*' \
     || case_has_matching_files "$case_dir" 'v1_Cs_shrinked_data_*'; then
    note_fail "use_shrink_abfs=f but the bundle still contains shrink artifacts (legacy or v1 shrink_sinvS/Cs_shrinked_data files)"
  else
    note_pass "no-shrink lane does not carry shrink artifacts from ABACUS"
  fi

  if [[ -f "$stru" ]] && grep -qiE '^[[:space:]]*ABFS_ORBITAL([[:space:]]|$)' "$stru"; then
    note_warn "STRU contains ABFS_ORBITAL while use_shrink_abfs=f; confirm this is intentional and not a mixed shrink/no-shrink lane"
  fi
elif [[ "$otf" == true ]]; then
  note_fail "set use_shrink_abfs explicitly for OTF"
fi

if grep -qiE '^use_pair_embedding_corr[[:space:]]*=[[:space:]]*t([[:space:]]|$)' "$librpa"; then
  if has_key_value "$scf" "out_pair_embedding_metric" "1"; then
    note_pass "pair-correction lane enables out_pair_embedding_metric = 1 in INPUT_scf"
  else
    note_fail "use_pair_embedding_corr=t but INPUT_scf is missing 'out_pair_embedding_metric 1'"
  fi

  scf_pair_cut="$(trim "$(get_value "$scf" "pair_embedding_distance_cut" || true)")"
  librpa_pair_cut="$(trim "$(get_value "$librpa" "pair_embedding_distance_cut" || true)")"
  if [[ -z "$scf_pair_cut" || -z "$librpa_pair_cut" ]]; then
    note_fail "pair-correction lane requires pair_embedding_distance_cut in both INPUT_scf and librpa.in"
  elif [[ "$scf_pair_cut" != "$librpa_pair_cut" ]]; then
    note_fail "pair_embedding_distance_cut mismatch: INPUT_scf=$scf_pair_cut librpa.in=$librpa_pair_cut"
  else
    note_pass "pair_embedding_distance_cut consistent across ABACUS and LibRPA: $scf_pair_cut"
  fi

  if has_active_key "$librpa" "pair_embedding_metric_thr"; then
    note_pass "librpa.in defines pair_embedding_metric_thr"
  else
    note_fail "use_pair_embedding_corr=t but librpa.in is missing pair_embedding_metric_thr"
  fi
fi

if [[ "$resolved_mode" == "gw" && "$resolved_system_type" == "molecule" ]]; then
  triplet="$(detect_kpt_triplet "$kpt" || detect_kpt_triplet "$kpt_scf" || true)"
  if [[ "$triplet" == "1 1 1" ]]; then
    note_pass "molecular GW route uses KPT=1 1 1"
  else
    note_fail "molecular GW route requires KPT=1 1 1"
  fi

  if has_key_value "$scf" "out_mat_xc" "1"; then
    note_pass "molecular GW route keeps out_mat_xc = 1"
  else
    note_fail "molecular GW route requires 'out_mat_xc 1' in INPUT_scf"
  fi

  if has_key_value "$scf" "exx_singularity_correction" "massidda"; then
    note_pass "molecular GW route keeps exx_singularity_correction = massidda"
  else
    note_fail "molecular GW route requires 'exx_singularity_correction massidda' in INPUT_scf so Coulomb files are generated"
  fi

  exx_ccp="$(trim "$(get_value "$scf" "exx_ccp_rmesh_times" || true)")"
  rpa_ccp="$(trim "$(get_value "$scf" "rpa_ccp_rmesh_times" || true)")"
  if [[ -n "$exx_ccp" && -n "$rpa_ccp" && "$exx_ccp" == "$rpa_ccp" ]]; then
    note_pass "molecular GW route keeps exx_ccp_rmesh_times equal to rpa_ccp_rmesh_times"
  else
    note_fail "molecular GW route requires exx_ccp_rmesh_times and rpa_ccp_rmesh_times to match"
  fi

  if grep -qiE '^[[:space:]]*gamma_only[[:space:]]+1([[:space:]]|$)' "$scf"; then
    note_pass "gamma_only 1 is enabled for the molecular GW route"
  else
    note_warn "gamma_only is not enabled; keep it route-aware rather than treating it as a hard global rule"
  fi

  if grep -qiE '^[[:space:]]*out_chg[[:space:]]+1([[:space:]]|$)' "$scf"; then
    note_warn "out_chg is enabled even though the short molecular GW route does not need NSCF"
  fi

  if grep -qiE '^[[:space:]]*out_mat_r[[:space:]]+1([[:space:]]|$)' "$scf"; then
    note_warn "out_mat_r is enabled even though the no-pyatb molecular GW route does not need it"
  fi

  if grep -qiE '^[[:space:]]*out_mat_hs2[[:space:]]+1([[:space:]]|$)' "$scf"; then
    note_warn "out_mat_hs2 is enabled even though the no-pyatb molecular GW route does not need it"
  fi

  if has_key_value "$librpa" "option_dielect_func" "53"; then
    note_pass "molecular GW route sets option_dielect_func = 53 (full-BZ analytic head/wing; required for atoms, molecules and supercells)"
  else
    note_fail "molecular GW route requires option_dielect_func = 53 in librpa.in (atoms, molecules and supercells do not run correctly with 3; user decision 2026-11-30)"
  fi

  if has_key_value "$librpa" "replace_w_head" "t"; then
    note_pass "molecular GW route sets replace_w_head = t"
  else
    note_warn "molecular GW route: replace_w_head is not t; every recorded option_dielect_func = 53 run used replace_w_head = t"
  fi

  if has_symmetry_key_value "$librpa" "exx" "f" && has_symmetry_key_value "$librpa" "gw" "f"; then
    note_pass "molecular GW route disables input symmetry flags in librpa.in"
  else
    note_fail "molecular GW route requires use_symmetry_exx = f and use_symmetry_gw = f in librpa.in"
  fi

  if has_key_value "$librpa" "use_shrink_abfs" "f"; then
    note_pass "molecular GW smoke route keeps use_shrink_abfs = f"
  else
    note_warn "use_shrink_abfs is not set to f; the tested molecular smoke route used no shrink"
  fi
fi

if [[ "$resolved_mode" == "rpa" ]]; then
  if grep -qiE '^[[:space:]]*option_dielect_func[[:space:]]*=[[:space:]]*3([[:space:]]|$)' "$librpa"; then
    note_warn "RPA route still contains GW-only setting option_dielect_func = 3"
  fi
  if grep -qiE '^[[:space:]]*output_gw_sigc_mat_rf[[:space:]]*=[[:space:]]*t([[:space:]]|$)' "$librpa"; then
    note_warn "RPA route still contains GW-only setting output_gw_sigc_mat_rf = t"
  fi
fi

# ---------------------------------------------------------------------------
# Band-path energy frame.
#
# Every band_* file carries absolute energies in the frame of the SCF that wrote
# it.  That frame contains the G=0 electrostatic reference, which moves when the
# cell changes (measured: MoS2 monolayer, Lz 20 -> 80 A shifts every band, and
# the Fermi level, by 3.76 eV while the gap moves by 0.03 meV).  LibRPA solves
# the quasiparticle equation on pade.get(e_trial - e_fermi), so a band path taken
# from one frame while efermi comes from another silently biases the band-path
# gap; measured -350 meV at Lz = 80 A with everything else identical.  The k-grid
# route is immune because its eigenvalues and efermi come from the same SCF.
#
# So a band path may only be reused by cases in the same frame.  Compare the
# band-path eigenvalues against this case's own band_out and fail on any rigid
# offset larger than the tolerance.
# ---------------------------------------------------------------------------
band_frame_tol_mev="0.5"

if [[ "$resolved_mode" == "gw" ]]; then
  input_dir_rel="$(trim "$(get_value "$librpa" "input_dir" || true)")"
  if [[ -n "$input_dir_rel" ]]; then
    case "$input_dir_rel" in
      /*) bp_dir="$input_dir_rel" ;;
      *)  bp_dir="$case_dir/$input_dir_rel" ;;
    esac
    bp_dir="${bp_dir%/}"

    eig1="$bp_dir/band_KS_eigenvalue_k_00001.txt"
    bpo="$bp_dir/band_out"

    if [[ -L "$eig1" ]]; then
      note_warn "$(basename "$bp_dir")/band_KS_eigenvalue_k_00001.txt is a symlink to $(readlink "$eig1"); confirm every case sharing it sits in the same SCF energy frame"
    fi

    if [[ -f "$eig1" && -f "$bpo" ]]; then
      # band_KS_eigenvalue_k_*.txt: ik iband weight E_Ha E_eV
      # band_out: 5 header lines, then per (ik,ispin) an "ik ispin" line and
      # nband lines "iband weight E_Ha E_eV".
      frame_report="$(awk '
        FNR == NR {
          if ($1 + 0 == 1) {
            ib = $2 + 0
            if (ib >= 1 && ib <= 400) { bp[ib] = $4 + 0 }
          }
          next
        }
        {
          if (FNR == 1) { nk = $1 + 0; next }
          if (FNR == 2) { nsp = $1 + 0; next }
          if (FNR == 3) { nb = $1 + 0; next }
          if (FNR == 4) { nbas = $1 + 0; next }
          if (FNR == 5) { ef = $1 + 0; next }
          if (FNR == 6) { next }
          ib = $1 + 0
          if (ib >= 1 && ib <= nb) { scf[ib] = $3 + 0 }
        }
        END {
          # Near-gap window only: deep states can genuinely couple to the
          # vacuum and would otherwise look like a frame mismatch.
          nlo = 11; nhi = 20
          cnt = 0; sum = 0; mn = 1e30; mx = -1e30
          for (b = nlo; b <= nhi; b++) {
            if (!(b in bp) || !(b in scf)) continue
            dv = scf[b] - bp[b]
            sum += dv; cnt++
            if (dv < mn) mn = dv
            if (dv > mx) mx = dv
          }
          if (cnt == 0) { print "NA 0 0 0"; exit }
          printf "OK %.12f %.12f %.12f\n", sum / cnt, mn, mx
        }
      ' "$eig1" "$bpo" 2>/dev/null || echo "NA 0 0 0")"

      frame_status="$(printf '%s' "$frame_report" | awk '{print $1}')"
      if [[ "$frame_status" == "OK" ]]; then
        frame_mev="$(printf '%s' "$frame_report" | awk '{printf "%.3f", $2 * 27.211386245988 * 1000}')"
        frame_spread="$(printf '%s' "$frame_report" | awk '{printf "%.3f", ($4 - $3) * 27.211386245988 * 1000}')"
        if awk -v a="$frame_mev" -v t="$band_frame_tol_mev" \
             'BEGIN { if (a < 0) a = -a; exit !(a > t) }'; then
          note_fail "band path is in a different energy frame: band_KS_eigenvalue differs from this case's own band_out by ${frame_mev} meV on bands 11-20 (spread ${frame_spread} meV). LibRPA takes efermi from this SCF but the band-path eigenvalues from the reused file, so pade.get(e_trial - e_fermi) is shifted and the band-path gap is biased. Regenerate the band path from this case's NSCF, or shift band_KS_eigenvalue_k_*.txt columns 4-5 and band_vxc_k_*.txt column 3 by ${frame_mev} meV."
        else
          note_pass "band path and this case's band_out share one energy frame (offset ${frame_mev} meV, spread ${frame_spread} meV)"
        fi
      else
        note_warn "could not compare the band path against band_out; check the frame by hand if the band path came from another cell"
      fi
    fi
  fi
fi

echo "SUMMARY: pass=$pass_count warn=$warn_count fail=$fail_count"

if [[ "$fail_count" -gt 0 ]]; then
  exit 1
fi

if [[ "$replicated" == true ]]; then
  echo "DONE: shared checks passed, task audit still required"
else
  echo "DONE: static checks passed"
fi
