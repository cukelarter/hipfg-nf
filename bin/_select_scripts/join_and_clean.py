#!/usr/bin/env python3
def join_and_clean(tmp_files_to_join, scripts_required):
    """Join the columns after the information-generating steps"""
    new_cols_strings = " ".join([i for i in tmp_files_to_join if ('${tag}' in i)])
    
    new_text = "\n"
    new_text += f"call_script $scripts_dir/column_imputing_scripts/join_multi_cols.sh $temp_dir/.tmp_new_refs_alts_${{tag}}.bed {new_cols_strings} $temp_dir/.unzipped_input_preformat_${{tag}}.bed\n"
    new_text += "rm $temp_dir/.tmp_new_refs_alts_${tag}.bed\n"
    
    if "FDR" in scripts_required:
        new_text += "rm $temp_dir/.tmp_all_fdrs_${tag}.txt\n"
    if "HGNC" in scripts_required:
        new_text += "rm $temp_dir/.new_hgnc_cols_${tag}.bed\n"
    if "genome_partition" in scripts_required:
        new_text += "rm $temp_dir/.target_pos_annot_${tag}.bed\n"

    return new_text
