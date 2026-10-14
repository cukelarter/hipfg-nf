#!/usr/bin/env python3
import logging
import os
import sys
import toml

logger = logging.getLogger(__name__)  

def add_gencode_annot(mdt_row_dict, config_dict, awk_dict, header_idx_dict, scripts_required):
    """Use the HGNC-Gencode file to annotate the input"""
    
    new_text = ""
    gene_table_str="none"
    if mdt_row_dict.get("target_table", "") != "NR" and mdt_row_dict.get("target_table", "NR") != "NR":
        gene_table_str=os.path.abspath(mdt_row_dict["target_table"])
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

        if (config_dict.get("TARGET_TABLE_lookup_col", "NR") != "NR"):
            try:
                tt_lookup_col=str(header_idx_dict["TARGET_TABLE_lookup_col"])
            except KeyError:
                logger.error("Field specified in TARGET_TABLE_lookup_col could not be found: \"{}\"".format(config_dict["TARGET_TABLE_lookup_col"]))
                sys.exit(1)
        else:
            tt_lookup_col="NR"
        gene_table_str+="___"+tt_lookup_col

        ## coord cols
        coord_cols = ["TARGET_TABLE_gene_chr_col", "TARGET_TABLE_gene_start_col", "TARGET_TABLE_is_base_one"]
        col_not_defined=0
        for i in coord_cols:
            if (config_dict.get(i, "NR") == "NR") or (config_dict.get(i, "") == ""):
                col_not_defined +=1
        if (col_not_defined!=0) and (col_not_defined!=3):
            logger.error("Please define all 3 of, or 0 of: TARGET_TABLE_gene_chr_col, TARGET_TABLE_gene_start_col, TARGET_TABLE_is_base_one.")
            sys.exit(1)

    # assume wd relation to resources #TODO: unless otherwise specified? replace with TOML read?
    init_toml = toml.load(mdt_row_dict['init_config'])
    resource_dir = init_toml["resource"]["resources_dir"]
    target_lookup_types = init_toml["resource"]["target_lookup_types"]
    target_lookup_types = target_lookup_types.replace("${resources_dir}", resource_dir).replace("$resources_dir", resource_dir)

    with open(target_lookup_types, "r") as f: expected_types=[ i.rstrip() for i in f ]
    
    if (not (config_dict.get("LOOKUP_TYPE", "NR") in expected_types)) and (mdt_row_dict.get("target_table", "NR") == "NR"):
        logger.error("LOOKUP_TYPE must be a valid look-up type found in ./resources/target_lookup_types.txt")
        sys.exit(1)

    if (header_idx_dict.get("LOOKUP_COL", awk_dict.get("LOOKUP_COL", "NR")) == "NR") and (mdt_row_dict.get("target_table", "NR") == "NR"):
        logger.error("LOOKUP_COL must be a column present in the input data.")
        sys.exit(1)

    use_chrom = awk_dict["chrom"][7:] if "chr" in awk_dict["chrom"] else awk_dict["chrom"].replace("$","")
    chrom_prefix = "chr" if "chr" in awk_dict["chrom"] else "none"
    target_is_fixed = 1 if (config_dict["target"][0]=="\"" and config_dict["target"][-1]=="\"") else 0 
    new_text += "call_script $scripts_dir/column_imputing_scripts/gencode_annot.sh $temp_dir/.tmp_new_refs_alts_${{tag}}.bed ${{tag}} $temp_dir $hgnc_ref_file $hipFG_root/resources/hgnc_joined_cols.txt {} \"{}\" {} \"{}\" \"{}\" \"{}\" 1 {} \"{}\"\n".format(awk_dict.get("LOOKUP_COL", header_idx_dict.get("LOOKUP_COL","NR")), config_dict.get("LOOKUP_TYPE", "NR"), use_chrom, awk_dict["chromStart"], "NR" if config_dict.get("target_strand", "")=="" else awk_dict["target_strand"], chrom_prefix, target_is_fixed, gene_table_str)
    
    return new_text
