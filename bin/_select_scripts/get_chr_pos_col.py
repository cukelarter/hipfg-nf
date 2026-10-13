#!/usr/bin/env python3
import re


def get_chr_pos_col(awk_dict, config_dict):
    """Call the script that adds a chr:(pos, 1-based) field. """
    if "position" in awk_dict:
        use_coord = awk_dict["position"].replace("-1","")
    else:
        use_coord = awk_dict["chromStart"].replace("-1","")
    new_text = "\ncall_script $scripts_dir/column_imputing_scripts/get_chr_pos_col.sh $temp_dir/.tmp_unzipped_input_${{tag}}.bed $tag $temp_dir {} {} {} {}\n".format(re.search("([0-9]+)", awk_dict["chrom"]).group(1), use_coord, config_dict["CHR_IS_NUM"], config_dict["IS_BASE_ONE"])
    new_text += "rm $temp_dir/.tmp_unzipped_input_${tag}.bed\n"
    return new_text
