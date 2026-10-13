#!/bin/bash

SCRIPT_DESCRIPTION="better_splitter.sh: Calls better_splitter.py. Takes pairs of columns to be split and what columns are to be pulled out. Also takes in the delimiters for each unique column."

if [ $# == 2 ]; then
	script_config=$2

    this_script_base=$(basename $0)
    this_script_base=${this_script_base%.sh}_var_
    while read line; do 
		new_var_name=$(echo "${line}" | cut -d'=' -f1)
        if [[ ${new_var_name} != "${this_script_base}"* ]]; then continue; fi
		
        new_var_name=${new_var_name#$this_script_base}
    
        new_value=$(echo "${line}" | cut -d'=' -f2-)

        declare ${new_var_name}="$(echo ${new_value} | sed 's@\"@@g')"
	done < $script_config

    in_file="${1}"

    better_splitter.py --in_file $in_file --out_file $out_file --chrom_info_file $chrom_info_file --to_extract $to_extract --delimiter_groups $delimiter_groups $chromosome_idx $chr_start $is_base_one
else
    python better_splitter.py $@
fi