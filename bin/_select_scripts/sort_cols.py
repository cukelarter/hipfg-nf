#!/usr/bin/env python3
def sort_cols(awk_dict):
    """Sort by the newly added chr:pos column."""
    new_text = "\ncall_script $scripts_dir/column_imputing_scripts/sort_columns.sh $temp_dir/.unzipped_input_w_chr_pos_${{tag}}.bed $temp_dir {0} $temp_dir/.unzipped_input_w_chr_pos_${{tag}}.bed\n".format(awk_dict["chr_colon_pos"])
    
    workflow_step_dict = { "sort_columns_script_required": 1,
        "sort_columns_var_in_file":"$temp_dir/.unzipped_input_w_chr_pos_${tag}.bed",
        "sort_columns_var_temp_dir": "$temp_dir",
        "sort_columns_var_sort_col": awk_dict["chr_colon_pos"],
        "sort_columns_var_out_name": "$temp_dir/.unzipped_input_w_chr_pos_${tag}.bed"
    }
    return new_text, workflow_step_dict
