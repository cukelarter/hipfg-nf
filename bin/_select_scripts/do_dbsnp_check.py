#!/usr/bin/env python3
import logging
import sys

logger = logging.getLogger(__name__)  

def do_dbsnp_check(awk_dict, config_dict, header_idx_dict):
    """Call the scripts to join with dbSNP and evaluated the joined file."""
    new_text = ""
    allele_a_col = awk_dict["og_ref"] if awk_dict["og_ref"]!="\"NR\"" else header_idx_dict.get("A1", awk_dict.get("A1", awk_dict["tested_allele"]))
    allele_b_col = awk_dict["og_alt"] if awk_dict["og_alt"]!="\"NR\"" else header_idx_dict.get("A2", awk_dict.get("A2", awk_dict["other_allele"]))
    try:
        _ = int(allele_a_col)
        _ = int(allele_b_col)
    except ValueError:
        logger.error("No valid alleles to verify assigned! Ensure ref+alt or A1+A2 are assigned. This may be due to an error in splitting assignments. Breaking.")
        sys.exit(1)
    
    allele_verif_run_mode="qtl" if config_dict["bed name"] == "bed3+17 qtl" else "gwas"
    var_use="rsid" if allele_verif_run_mode=="gwas" else "variant_id"
    new_text += "call_script $scripts_dir/QC_scripts/compare_ref_to_dbSNP_chrPos.sh $temp_dir/.unzipped_input_w_chr_pos_${{tag}}.bed $scripts_dir ${{tag}} $temp_dir $dbSNP_ref_file {} {} {} {} \"{}\" {} {} \"{}\" \"{}\" \"{}\" \"$samtools_use\" \"$reference_genome\" \"{}\" \"{}\"\n".format(awk_dict["chr_colon_pos"], awk_dict["target"], 
        allele_a_col, allele_b_col,
        awk_dict.get(var_use, "NR") if (config_dict["bed name"] != "bed3+11 gwas") else "NR",
        awk_dict["tested_allele"], awk_dict.get("other_allele","NR"), # other allele may be missing if using A1/A2/tested
        awk_dict.get("og_ref", "NR"), awk_dict.get("og_alt", "NR"), config_dict.get("IGNORE_REF_MISMATCH", False),
        allele_verif_run_mode, config_dict["KEEP_ALL_VALID_ASSOCIATIONS"])
    new_text += "rm $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed\n"

    workflow_step_dict = {
        "compare_ref_to_dbSNP_chrPos_script_required": 1,
        "compare_ref_to_dbSNP_chrPos_var_in_dat": "$temp_dir/.unzipped_input_w_chr_pos_${{tag}}.bed",
        "compare_ref_to_dbSNP_chrPos_var_scripts_dir": "$scripts_dir",
        "compare_ref_to_dbSNP_chrPos_var_tag": "${tag}",
        "compare_ref_to_dbSNP_chrPos_var_output_dir": "$temp_dir",
        "compare_ref_to_dbSNP_chrPos_var_dbSNP_ref": "$dbSNP_ref_file",
        "compare_ref_to_dbSNP_chrPos_var_in_pos_col": awk_dict["chr_colon_pos"],
        "compare_ref_to_dbSNP_chrPos_var_target_col": awk_dict["target"],
        "compare_ref_to_dbSNP_chrPos_var_allele1_col": allele_a_col,
        "compare_ref_to_dbSNP_chrPos_var_allele2_col": allele_b_col,
        "compare_ref_to_dbSNP_chrPos_var_old_rsid_col": awk_dict.get(var_use, "NR") if (config_dict["bed name"] != "bed3+11 gwas") else "NR",
        "compare_ref_to_dbSNP_chrPos_var_tested_allele_col": awk_dict["tested_allele"],
        "compare_ref_to_dbSNP_chrPos_var_other_allele_col": awk_dict.get("other_allele","NR"),
        "compare_ref_to_dbSNP_chrPos_var_ref_allele_col": awk_dict.get("og_ref", "NR"),
        "compare_ref_to_dbSNP_chrPos_var_alt_allele_col": awk_dict.get("og_alt", "NR"),
        "compare_ref_to_dbSNP_chrPos_var_force_run": config_dict.get("IGNORE_REF_MISMATCH", False),
        "compare_ref_to_dbSNP_chrPos_var_samtools_path": "${samtools_use}",
        "compare_ref_to_dbSNP_chrPos_var_reference_genome_path": "${reference_genome}",
        "compare_ref_to_dbSNP_chrPos_var_run_mode": allele_verif_run_mode,
        "compare_ref_to_dbSNP_chrPos_var_keep_all": config_dict["KEEP_ALL_VALID_ASSOCIATIONS"],
        "compare_ref_to_dbSNP_chrPos_var_testing_mode": 0
    }

    return new_text, workflow_step_dict
