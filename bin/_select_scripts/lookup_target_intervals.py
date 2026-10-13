#!/usr/bin/env python3
import logging
import os
import sys

logger = logging.getLogger(__name__)  

def lookup_target_intervals(input_df, header_idx_dict, awk_dict, config_dict):
    """Look up the discovered target information"""
    
    ## additional section for target table case
    new_text = ""
    gene_table_str="none"
    if input_df.get("target_table", "NR") != "NR":
        gene_table_str=os.path.abspath(input_df["target_table"])
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_has_header", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_target_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_ensembl_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_gene_sym_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_gene_chr_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_gene_start_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_gene_end_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_gene_strand_col", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_is_base_one", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_keep_all", "NR") 
        gene_table_str+="___"+config_dict.get("TARGET_TABLE_lookup_col", "NR") 
        
        ## coord cols
        coord_cols = ["TARGET_TABLE_gene_chr_col", "TARGET_TABLE_gene_start_col",  "TARGET_TABLE_is_base_one"]
        col_not_defined=0
        for i in coord_cols:
            if (config_dict.get(i, "NR") == "NR") or (config_dict.get(i, "") == ""):
                col_not_defined +=1
        if (col_not_defined!=0) and (col_not_defined!=3):
            logger.error("Please define all 3 of, or 0 of: TARGET_TABLE_gene_chr_col, TARGET_TABLE_gene_start_col, TARGET_TABLE_is_base_one.")
            sys.exit(1)
            
    target_is_fixed = 1 if (config_dict["target"][0]=="\"" and config_dict["target"][-1]=="\"") else 0 
    
    new_text = "\n\ngenome_partition_ref=$genome_partition/bed6/{}/giggle_index/".format(input_df["genome_build"].lower())
    
    use_target_end = awk_dict["TARGET_END"]
    if awk_dict["TARGET_END"] == awk_dict["TARGET_START"]+"+1":
        use_target_end = "NR"

    use_chrom = awk_dict["chrom"][7:] if "chr" in awk_dict["chrom"] else awk_dict["chrom"][1:]
    use_chrom_start = awk_dict["chromStart"].split("-")[0]
    new_text += "\ncall_script $scripts_dir/column_imputing_scripts/lookup_target_intervals.sh $temp_dir/.tmp_new_refs_alts_${{tag}}.bed $temp_dir/.target_pos_annot_${{tag}}.bed \"$genome_partition_ref\" $hgnc_ref_file ${{tag}} {} {} {} {} {} {} {} {} {} {}\n".format(config_dict["IS_BASE_ONE"], 
        use_chrom, use_chrom_start, awk_dict["target_strand"],
        header_idx_dict.get("TARGET_CHROM", awk_dict["TARGET_CHROM"]), 
        header_idx_dict.get("TARGET_START", awk_dict["TARGET_START"]), use_target_end,
        gene_table_str, header_idx_dict.get("target", awk_dict["target"]), target_is_fixed)
    
    return new_text
