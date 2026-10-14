#!/usr/bin/env python3
import logging

from _select_scripts.add_gencode_annot import add_gencode_annot
from _select_scripts.do_dbsnp_check import do_dbsnp_check
from _select_scripts.do_position_split import do_position_split
from _select_scripts.get_fdr import get_fdr
from _select_scripts.join_and_clean import join_and_clean
from _select_scripts.lookup_target_intervals import lookup_target_intervals
from _select_scripts.sort_cols import sort_cols

logger = logging.getLogger(__name__)  

def create_script_qtl(mdt_row_dict, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_required):
    """Use the previous functions to stitch together a functional script.
    Num col: the total number of columns, from which dbSNP_ref and dbSNP_alt can be derived."""
    workflow_multistep_dict = {}

    new_script = ""

    if "position_splitter" in scripts_required:
        new_script_frag, workflow_step_dict = do_position_split(awk_dict, config_dict, header_idx_dict_full, scripts_required)
        new_script += new_script_frag
        workflow_multistep_dict.update(workflow_step_dict)

    ## sort after adding chr:pos column
    new_script_frag, workflow_step_dict = sort_cols(awk_dict)    
    workflow_multistep_dict.update(workflow_step_dict)
    new_script += new_script_frag
        
    new_script += "\n"
    config_dict["SEPARATE_VARIANT_TYPES"] = config_dict.get("SEPARATE_VARIANT_TYPES",False)

    ## join with and evaluate against dbSNP
    new_script_frag, workflow_step_dict = do_dbsnp_check(awk_dict, config_dict, header_idx_dict)
    new_script += new_script_frag
    workflow_multistep_dict.update(workflow_step_dict)
    
    ## 3. join with the HGNC set. Pull the gene symbol from the hgnc if necessary. No longer use a separate script for this.
    tmp_files_to_join=[]
    
    new_script += "\n"
    if "HGNC" in scripts_required:
        new_script += add_gencode_annot(mdt_row_dict, config_dict, awk_dict, header_idx_dict, scripts_required)
        tmp_files_to_join.append("$temp_dir/.new_hgnc_cols_${tag}.bed")
            
    ## search the target intervals against the genome partition
    if "genome_partition" in scripts_required:
        new_script += lookup_target_intervals(mdt_row_dict, header_idx_dict, awk_dict, config_dict,)
        tmp_files_to_join.append("$temp_dir/.target_pos_annot_${tag}.bed")
    
    if not ("genome_partition" in scripts_required or "HGNC" in scripts_required):
        logger.warning("No gene verification is being called! Is there a genomic target to be assigned in target? Or a genomic position to be provided in TARGET_CHROM+TARGET_START?")
    
    ## FDR adjustment
    if "FDR" in scripts_required:
        new_script += get_fdr(awk_dict, config_dict)
        tmp_files_to_join.append("$temp_dir/.tmp_all_fdrs_${tag}.txt")

    ## join all files generated, clean up temp files
    new_script += "\n"
    if len(tmp_files_to_join) > 0:
        new_script += join_and_clean(tmp_files_to_join, scripts_required)
    
    new_script = new_script.replace("\"\"NR\"\"","\"NR\"") # remove when NR is flanked by TWO double quotes on each side
    
    return new_script, "$temp_dir/.unzipped_input_preformat_${tag}.bed" if len(tmp_files_to_join)>0 else "$temp_dir/.tmp_new_refs_alts_${tag}.bed", workflow_multistep_dict
