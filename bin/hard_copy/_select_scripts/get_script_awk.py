#!/usr/bin/env python3
def get_script_awk(config_dict, prev_file):
    """Call the awk-reformatting script. This script was written elsewhere."""
        
    new_script = "\n"

    if config_dict.get("SEPARATE_VARIANT_TYPES", False):
        awk_command = "call_script $temp_dir_no_date/awk_script_${tag}.sh " + prev_file + " $temp_dir/formatted_output_${tag}_SNP.bed" + " $temp_dir/formatted_output_${tag}_OTHER.bed\n"
        
        if (config_dict.get("CREATE_PVALUE_ONLY_FILE")):
            awk_command_pvalue = "call_script $temp_dir_no_date/awk_script_${tag}_pvalue_only.sh " + prev_file + " $temp_dir/formatted_output_${tag}_SNP_pvalue_only.bed" + " $temp_dir/formatted_output_${tag}_OTHER_pvalue_only.bed\n"

    else:
        awk_command = "call_script $temp_dir_no_date/awk_script_${tag}.sh " + prev_file + " $temp_dir/formatted_output_${tag}.bed\n"
    
        if (config_dict.get("CREATE_PVALUE_ONLY_FILE")):
            awk_command_pvalue = "call_script $temp_dir_no_date/awk_script_${tag}_pvalue_only.sh " + prev_file + " $temp_dir/formatted_output_${tag}_pvalue_only.bed\n"

    if config_dict.get("CREATE_PVALUE_ONLY_FILE"):
        new_script += awk_command + awk_command_pvalue + f"\nrm {prev_file}\n"
    else:
        new_script += awk_command + f"\nrm {prev_file}\n"

    return new_script, "$temp_dir/formatted_output_${{tag}}{}.bed"
