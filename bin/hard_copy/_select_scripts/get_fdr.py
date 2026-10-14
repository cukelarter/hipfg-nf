#!/usr/bin/env python3
def get_fdr(awk_dict, config_dict):
    """Use the p-values to get target-adjusted FDRS"""
    pval_col = awk_dict["pval"] if config_dict.get("PVALUE_STRATEGY", "NR")!="raise10" else awk_dict["pval"][6:-2] #(10^($6))
    new_text = "call_script $scripts_dir/column_imputing_scripts/get_FDRs.sh $temp_dir/.tmp_new_refs_alts_${{tag}}.bed ${{tag}} $scripts_dir {} {} \"{}\" $temp_dir\n".format(pval_col, awk_dict["target"], config_dict.get("PVALUE_STRATEGY", "NR"))
    return new_text
