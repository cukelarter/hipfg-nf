#!/usr/bin/env python3
"""
Take in the master config, and write the program that calls the other scripts. This will write a bash script, which:
1. Calls the Python script which writes an awk command for data reformatting
2. Calls the bash scripts that acquire any missing information needed for a fully processed FILER entry

Write the script to execute the re-formatting. 
"""
import logging
import os

from _select_scripts.create_script_gwas import create_script_gwas
from _select_scripts.create_script_interaction import create_script_interaction
from _select_scripts.create_script_qtl import create_script_qtl
from _select_scripts.get_script_awk import get_script_awk
from _select_scripts.get_script_end import get_script_end
from _select_scripts.get_script_start import get_script_start
from _select_scripts.move_old_logs import move_old_logs

logger = logging.getLogger(__name__)  

def main(mdt_row_dict, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_req, run_for_filer, is_simple_mdt): 
    ## get awk as dict
    workflow_param_dict = {}

    pipeline_script, last_file, workflow_step_dict = get_script_start(mdt_row_dict, config_dict, header_idx_dict, header_idx_dict_full, awk_dict, scripts_req)
    workflow_param_dict.update(workflow_step_dict)
    ## 
    if config_dict["SPLIT_CHR"]:
        presplit_pipeline_script = pipeline_script
        
        ##TODO: remove the chr-splitting section. do it better
        split_script = pipeline_script.split("\n")
        last_line = [ i for i in range(2,len(split_script)) if (split_script[i].strip() == "}") and (split_script[i-1].strip() == "echo") and (split_script[i-2].strip() == "echo") ]
        last_line = last_line[0]    

        pipeline_script = "\n".join(pipeline_script.split("\n")[:(last_line+1)])
        
        logger.warning(f"Replacing pipeline split tag {mdt_row_dict['fileid']} with <my replacement tag>")
        pipeline_script=pipeline_script.replace("tag={}".format(mdt_row_dict["fileid"]), "tag=<my replacement tag>") + "\n"
    
    skip_awk = False
    
    ## write middle portion of script depending on special data types
    if config_dict["bed name"] == "bed3+17 qtl":
        new_section, last_file, workflow_step_dict = create_script_qtl(mdt_row_dict, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_req)
        pipeline_script += new_section
        workflow_param_dict.update(workflow_step_dict)
        logger.info(workflow_param_dict)

    if config_dict["bed name"] == "bed3+11 gwas":
        new_section, last_file = create_script_gwas(mdt_row_dict, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_req)
        pipeline_script += new_section
    
    if config_dict["bed name"] == "bed4+19 interact":
        new_section, last_file, skip_awk, config_dict = create_script_interaction(mdt_row_dict, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_req)
        pipeline_script += new_section
        
    new_section, last_file = get_script_awk(config_dict, last_file)
    pipeline_script += new_section

    if config_dict["bed name"] == "bed4+19 interact":
        pipeline_script += "\ncall_script $scripts_dir/column_imputing_scripts/reformat_interactions.sh $temp_dir/formatted_output_${tag}.bed $temp_dir/formatted_output_${tag}.bed_2 ${chromInfo_ref_file}"
        pipeline_script += "\nmv $temp_dir/formatted_output_${tag}.bed_2 $temp_dir/formatted_output_${tag}.bed"

    if config_dict["SPLIT_CHR"]:
        if config_dict["SEPARATE_VARIANT_TYPES"]:
            type_tags=["_SNP","_OTHER"]
        else:
            type_tags=[""]
        
        for type_tag in type_tags:
            presplit_pipeline_script += f"""
echo -n "" > $temp_dir/formatted_output_${{tag}}{type_tag}.bed
for formatted_out in $(ls $temp_dir/formatted_output_${{tag}}_chr*{type_tag}.bed); do
    cat $formatted_out >> $temp_dir/formatted_output_${{tag}}{type_tag}.bed
    rm $formatted_out
done
"""
        
        presplit_pipeline_script += get_script_end(mdt_row_dict, last_file, header_idx_dict, awk_dict, config_dict, scripts_req, run_for_filer, is_simple_mdt)
        new_auto_pipeline=os.path.join(mdt_row_dict["temp_directory"], "auto_pipeline_{}.sh".format(mdt_row_dict["fileid"]))
        
        if os.path.exists(new_auto_pipeline):
            if not config_dict["force_overwrite"]: logger.warning("Previous auto-pipeline detected! Saving old script, awk, and sample-log alongside old run-log.")
            move_old_logs(mdt_row_dict)
        
        with open(new_auto_pipeline, "w") as f:
            f.write(presplit_pipeline_script)
        
        with open(new_auto_pipeline, "w") as f:
            f.write(pipeline_script)

    else:
        pipeline_script += get_script_end(mdt_row_dict, last_file, header_idx_dict, awk_dict, config_dict, scripts_req, run_for_filer, is_simple_mdt)
        
        new_auto_pipeline=os.path.join(mdt_row_dict["temp_directory"], "auto_pipeline_{}.sh".format(mdt_row_dict["fileid"]))
        if os.path.exists(new_auto_pipeline):
            # if not config_dict["force_overwrite"]: logger.warning("Previous auto-pipeline detected! Saving old script, awk, and sample-log alongside old run-log.")
            logger.warning("Previous auto-pipeline detected, overwriting! (Temporary Default)")
            # move_old_logs(mdt_row_dict)
                   
        with open(os.path.join(mdt_row_dict["temp_directory"], "auto_pipeline_{}.sh".format(mdt_row_dict["fileid"])), "w") as f:
            f.write(pipeline_script)

    all_script_names = ["better_splitter", "compare_ref_to_dbSNP_chrPos", "complete_interact", "complete_interact_2",
    "filter_by_fdr", "gencode_annot", "get_FDRs", "get_metadata_row", "get_size_and_stats", "giggle_script"
    "gzip_final", "position_splitter", "reformat_interactions", "script_name", "sort_columns",
    "tabix_on_zipped", "unzip_input"]

    for script_name in all_script_names:
        if not script_name + "_script_required" in workflow_param_dict.keys(): workflow_param_dict[ script_name + "_script_required" ]=1

    with open(os.path.join(mdt_row_dict["temp_directory"], "env_vars_{}.sh".format(mdt_row_dict["fileid"])), "w") as f:
        workflow_param_dict = { k:str(workflow_param_dict[k]).replace("\"", "") for k in workflow_param_dict.keys() }
        f.write("\n".join([ "{}=\"{}\"".format(k, workflow_param_dict[k]) for k in workflow_param_dict.keys() ]))
