#!/usr/bin/env python3
import os
import re
import sys
import logging

logger = logging.getLogger(__name__)  

def get_script_start(input_df, config_dict, header_idx_dict, header_idx_dict_full, awk_dict, scripts_req):
    """Use the previous functions to stitch together a functional script.
    Num col: the total number of columns, from which dbSNP_ref and dbSNP_alt can be derived."""

    awk_script="""#!/bin/bash
set -e

my_date="{}"    
init_config={}
hipFG_root={}    
declare -x hipFG_root
source $init_config    
genome_build={}

reference_genome="reference_genome_${{genome_build}}"; reference_genome=${{!reference_genome}}
dbSNP_ref_file="dbSNP_${{genome_build}}"; dbSNP_ref_file=${{!dbSNP_ref_file}}
chromInfo_ref_file="chromInfo_${{genome_build}}"; chromInfo_ref_file=${{!chromInfo_ref_file}}
hgnc_ref_file="hgnc_gencode_${{genome_build}}"; hgnc_ref_file=${{!hgnc_ref_file}}
genome_partition_ref="genome_partition_${{genome_build}}"; genome_partition_ref=${{!genome_partition_ref}}

declare -x python_use
declare -x tabix_use
declare -x Giggle
declare -x bgzip_use

tag={}
output_dir={}
datestamp_for_temp=${{datestamp_for_temp:-$(date +%m%d%y_%H%M%S)}}

temp_dir={}/${{datestamp_for_temp}}
temp_dir_no_date={}

scripts_dir=$hipFG_root/src
MAX_RAM=${{MAX_RAM:-5000}}

mkdir -p $temp_dir
mkdir -p ${{temp_dir}}/sample_logs

stdout_log=${{temp_dir}}/sample_logs/sample_log_${{tag}}_stdout.log
stderr_log=${{temp_dir}}/sample_logs/sample_log_${{tag}}_stderr.log
stats_log=${{temp_dir}}/sample_logs/stats_log_${{tag}}.txt
verbose_script={}

# Redirect to stdout and err to the sample logs
echo "Running $(realpath $0)" > $stdout_log
cat $(realpath $0) >> $stdout_log
sed -i 's/^/## /' $stdout_log
echo -e "\n---------\n" >> $stdout_log
echo -n "" > $stats_log

exec 3>&1
exec 4>&2

if [ $verbose_script == "true" ]; then
    exec > >(tee -a $stdout_log)
else
    exec >> $stdout_log
fi
exec 2> >(tee -a $stderr_log >&2)

declare -x scripts_dir
declare -x MAX_RAM
echo -e "Running sample $tag with hipFG version $(cat $hipFG_root/VERSION).\\n"
start_time=$(date +%s)
call_script () {{
    # before running the script, record the time and 
    in_script=$1
    date
    echo All arguments: \"$@\"
	
    prestep_time=$(date +%s)
	day_dur=$(echo "($prestep_time-$start_time)/(3600*24)" | bc) # automatically rounds down
    hr_dur=$(echo "(($prestep_time-$start_time)/3600)%24" | bc | xargs printf "%02d")
    min_dur=$(echo "(($prestep_time-$start_time)/60)%60" | bc | xargs printf "%02d")
    sec_dur=$(echo "(($prestep_time-$start_time))%60" | bc | xargs printf "%02d")
    echo PRE-STEP TOTAL ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur

	## print description for this script
	grep SCRIPT_DESCRIPTION $in_script
	
    ## run the script with args as intended.
    bash \"$@\" >> $stats_log
    
    post_step_time=$(date +%s)
	day_dur=$(echo "($post_step_time-$prestep_time)/(3600*24)" | bc) # automatically rounds down
    hr_dur=$(echo "(($post_step_time-$prestep_time)/3600)%24" | bc | xargs printf "%02d")
    min_dur=$(echo "(($post_step_time-$prestep_time)/60)%60" | bc | xargs printf "%02d")
    sec_dur=$(echo "(($post_step_time-$prestep_time))%60" | bc | xargs printf "%02d")
    echo THIS STEP ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur
    
	day_dur=$(echo "($post_step_time-$start_time)/(3600*24)" | bc) # automatically rounds down
    hr_dur=$(echo "(($post_step_time-$start_time)/3600)%24" | bc | xargs printf "%02d")
    min_dur=$(echo "(($post_step_time-$start_time)/60)%60" | bc | xargs printf "%02d")
    sec_dur=$(echo "(($post_step_time-$start_time))%60" | bc | xargs printf "%02d")
    echo POST-STEP TOTAL ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur
    
    echo
    echo
}}
""".format(input_df["date_key"], input_df["init_config"], os.path.dirname(os.path.dirname(__file__)), input_df["genome_build"], 
    input_df["fileid"], input_df["output_directory"], input_df["temp_directory"], input_df["temp_directory"], config_dict["verbose_auto_scripts"])

    if config_dict["use_same_temp_subdir"]:
        awk_script=awk_script.replace("${datestamp_for_temp:-$(date +%m%d%y_%H%M%S)}", "job_temp_files")
    
    ### special circumstances for if splitting by chromosome. TODO: move this to its own function or section(?)
    workflow_step_dict = {}
    if config_dict["SPLIT_CHR"]:
        awk_script += "call_script $scripts_dir/unzip_by_chr.sh {} $tag $temp_dir {} {}\n".format(input_df["input_file"], config_dict["HAS_HEADER"], header_idx_dict["chr"])
        awk_script += """mkdir -p $temp_dir/chr_logs
echo "Running pipeline for each chromosome. Below are the chr files:"

echo "----"
ls $temp_dir/.tmp_unzipped_input_${{tag}}_chr*.bed
echo "----"
        
echo -n "" > $temp_dir/chr_scripts_${{tag}}.txt
for chr_file in $(ls $temp_dir/.tmp_unzipped_input_${{tag}}_chr*.bed); do
    new_chr=$(echo $chr_file | rev | cut -d '.' -f 2 | cut -d '_' -f 1 | rev)
    sed "s/<my replacement tag>/${{tag}}_${{new_chr}}\\nsplit_chr=${{new_chr}}/" $temp_dir/auto_pipeline_${{tag}}_byChr.sh > $temp_dir/auto_pipeline_${{tag}}_${{new_chr}}.sh
    sed -i.bak "s/awk_script_.*\\.sh \$temp/awk_script_${{tag}}.sh \$temp/g" $temp_dir/auto_pipeline_${{tag}}_${{new_chr}}.sh && rm $temp_dir/auto_pipeline_${{tag}}_${{new_chr}}.sh.bak
    echo "bash $temp_dir/auto_pipeline_${{tag}}_${{new_chr}}.sh > $temp_dir/chr_logs/chr_log_${{tag}}_${{new_chr}}.txt" >> $temp_dir/chr_scripts_${{tag}}.txt
done
parallel -a $temp_dir/chr_scripts_${{tag}}.txt --jobs {} --joblog $temp_dir/pipeline_log_by_chr_${{tag}}.txt "{{}}"
""".format(config_dict["JOBS_PER_SAMPLE"])

        if config_dict["JOBS_PER_SAMPLE"] == 1:
            awk_script = awk_script.replace(re.search(".*(parallel.*)", awk_script).group(1), "bash $temp_dir/chr_scripts_${tag}.txt > $temp_dir/chr_logs/chr_log_${tag}_${new_chr}.txt")
    else:
        unzip_filter_string = ""
        for i in range(10):
            if i==0:
                configField="FILTER_COL"
            else:
                configField="FILTER_COL_"+str(i)

            if configField in config_dict:
                try:
                    filter_col = config_dict[configField][:config_dict[configField].index("-filter")]
                    filter_val = config_dict[configField][(7+config_dict[configField].index("-filter")):]
                    internal_filter = header_idx_dict_full[filter_col]
                    unzip_filter_string += "," +str(internal_filter) + "___" + str(filter_val)
                except IndexError:
                    logger.error(f"{filter_col} is not a known field to filter by.")
                    sys.exit(1)

        config_dict["unzip_filter_string"]="none" if unzip_filter_string=="" else unzip_filter_string[1:]
        config_dict["unzip_input_target_chr"]="none"
        config_dict["unzip_input_target_coord"]="none"
        config_dict["unzip_input_target_coord_end"]="none"

        if config_dict["bed name"]=="bed4+19 interact":
            config_dict["unzip_input_chr"]=awk_dict["sourceChrom"]
            config_dict["unzip_input_coord"]=awk_dict["sourceStart"].replace("-1","")
            config_dict["unzip_input_coord_end"]=awk_dict["sourceEnd"].replace("-1","")
            config_dict["unzip_input_target_chr"]=awk_dict["targetChrom"]
            config_dict["unzip_input_target_coord"]=awk_dict["targetStart"].replace("-1","")
            config_dict["unzip_input_target_coord_end"]=awk_dict["targetEnd"].replace("-1","")
        else:
            config_dict["unzip_input_chr"]=awk_dict["chrom"]
            if "gwas" in config_dict["bed name"]:
                config_dict["unzip_input_coord"] = awk_dict["position"].replace("-1","")
                config_dict["unzip_input_coord_end"] = "none"
            else:
                config_dict["unzip_input_coord"] = awk_dict["chromStart"].replace("-1","")
                config_dict["unzip_input_coord_end"] = awk_dict.get("chromEnd", "none")

        config_dict["bed name no spaces"] = config_dict["bed name"].replace(" ", "_")
        config_dict["unzip_chr_col_via_pos_split"] = 1 if "chr_colon_pos_via_position_splitter" in scripts_req else 0
        
        awk_script += f"call_script $scripts_dir/unzip_input.sh \"{input_df['input_file']}\" $tag $temp_dir {config_dict['HAS_HEADER']} $chromInfo_ref_file {config_dict['unzip_filter_string']} {config_dict['unzip_input_chr']} {config_dict['unzip_input_coord']} {config_dict['unzip_input_coord_end']} {config_dict['unzip_input_target_chr']} {config_dict['unzip_input_target_coord']} {config_dict['unzip_input_target_coord_end']} {config_dict['CHR_IS_NUM']} {config_dict['IS_BASE_ONE']} {config_dict['bed name no spaces']} {config_dict['unzip_chr_col_via_pos_split']}\n"

        workflow_step_dict = {
            "unzip_input_script_required": 1, # trivial, all inputs will go through this step
            "unzip_input_var_input_file": input_df['input_file'],
            "unzip_input_var_tag": input_df["fileid"], 
            "unzip_input_var_temp_dir": "${temp_dir}", ## TODO: ensure this is set elsewhere
            "unzip_input_var_has_header": config_dict['HAS_HEADER'],
            "unzip_input_var_chromInfo_file": "${chromInfo_ref_file}",
            "unzip_input_var_filter_string": config_dict['unzip_filter_string'], 
            "unzip_input_var_chr_col": config_dict['unzip_input_chr'],
            "unzip_input_var_pos_col": config_dict['unzip_input_coord'],
            "unzip_input_var_posEnd_col": config_dict['unzip_input_coord_end'],
            "unzip_input_var_targetChr_col": config_dict['unzip_input_target_chr'],
            "unzip_input_var_targetPos_col": config_dict['unzip_input_target_coord'],
            "unzip_input_var_targetPosEnd_col": config_dict['unzip_input_target_coord_end'],
            "unzip_input_var_chr_is_num": config_dict['CHR_IS_NUM'],
            "unzip_input_var_is_base_one": config_dict['IS_BASE_ONE'],
            "unzip_input_var_bed_format": config_dict['bed name no spaces'],
            "unzip_input_var_force_no_chr_col": config_dict['unzip_chr_col_via_pos_split']
        }

    
    return awk_script, "$temp_dir/.tmp_unzipped_input_${tag}.bed", workflow_step_dict
