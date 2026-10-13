#!/usr/bin/env python3
from _select_scripts.do_dbsnp_check import do_dbsnp_check
from _select_scripts.do_position_split import do_position_split
from _select_scripts.sort_cols import sort_cols


def create_script_gwas(input_df, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_required):
    """Use the previous functions to stitch together a functional script.
    Num col: the total number of columns, from which dbSNP_ref and dbSNP_alt can be derived."""
    new_script = ""

    if "position_splitter" in scripts_required:
        new_script += do_position_split(awk_dict, config_dict, header_idx_dict_full, scripts_required)
    
    ## sort after adding chr:pos column
    new_script += sort_cols(awk_dict)    
        
    new_script += "\n"
    config_dict["SEPARATE_VARIANT_TYPES"] = config_dict.get("SEPARATE_VARIANT_TYPES", False)

    ## join with and evaluate against dbSNP
    awk_dict["target"] = "\"placeholder\""
    new_script += do_dbsnp_check(awk_dict, config_dict, header_idx_dict)
     
    new_script = new_script.replace("\"\"NR\"\"","\"NR\"") # remove when NR is flanked by TWO double quotes on each side
    
    return new_script, "$temp_dir/.tmp_new_refs_alts_${tag}.bed"
