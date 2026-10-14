#!/usr/bin/env python3
from _select_scripts.do_position_split import do_position_split
from _write_awk.get_header_and_first import get_header_and_first


def create_script_interaction(input_df, config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_required):
    """Call the necessary scripts for interaction data.
    Possible to-do: refactor more as functions; less important because expected to be less expandible than QTL->GWAS.
    """
    skip_awk = False
    new_script = ""
    # if "reformat_interactions" in scripts_required:
    ## get column information to store the extra columns
    _header_list, _ = get_header_and_first(input_df["input_file"], config_dict)

    if "position_splitter" in scripts_required:
        new_script += do_position_split(awk_dict, config_dict, header_idx_dict_full, scripts_required)

    for intField in ["name", "score", "value", "exp", "color", "data_source", "cell_type"]:
        if " " in str(awk_dict.get(intField, "NR")):
            awk_dict[intField]="\"" + awk_dict[intField] + "\""

    new_script += "\ncall_script $scripts_dir/column_imputing_scripts/complete_interact.sh $temp_dir/.tmp_unzipped_input_${tag}.bed $temp_dir/.tmp_remaining_fields_${tag}.bed " + \
        " ".join([ str(header_idx_dict.get(i,awk_dict.get(i, "NR"))) for i in ["sourceChrom", "targetChrom", "name_info", "score", "value", "exp", "color", "sourceName", "sourceStrand", "targetName", "targetStrand", "data_source", "cell_type", "SCORE_STRATEGY"]])

    new_script += "\n\ncall_script $scripts_dir/column_imputing_scripts/complete_interact_2.sh $temp_dir/.tmp_remaining_fields_${tag}.bed $temp_dir/.tmp_add_anchor_genes_${tag}.bed $genome_partition_ref $tag " + \
        " ".join([ str(header_idx_dict.get(i, awk_dict.get(i, "NR"))) for i in ["sourceChrom", "sourceStart", "sourceEnd", "targetChrom", "targetStart", "targetEnd"]]) + " " + config_dict["ANCHOR_ANNOT_STRATEGY"]
    last_file = "$temp_dir/.tmp_add_anchor_genes_${tag}.bed"
    new_script += "\nrm $temp_dir/.tmp_unzipped_input_${tag}.bed\n"
    new_script += "rm $temp_dir/.tmp_remaining_fields_${tag}.bed\n"

    return new_script, last_file, skip_awk, config_dict
