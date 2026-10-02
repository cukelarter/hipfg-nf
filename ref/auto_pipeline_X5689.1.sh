#!/bin/bash
set -e

my_date="Wed Jul  8 19:15:47 UTC 2026"    
init_config=/mnt/ebs/jackal/FILER2/hipFG_workspace/hipFG_production.ini
hipFG_root=/mnt/ebs/jackal/FILER2/hipFG_workspace/hipFG    
declare -x hipFG_root
source $init_config    
genome_build=hg38

if [ $genome_build = "hg19" ]; then
    reference_genome="$reference_genome_hg19"
    dbSNP_ref_file="$dbSNP_hg19"
    chromInfo_ref_file="$chromInfo_hg19"
    hgnc_ref_file="$hgnc_gencode_hg19"
elif [ $genome_build = "hg38" ]; then
    reference_genome="$reference_genome_hg38"
    dbSNP_ref_file="$dbSNP_hg38"
    chromInfo_ref_file="$chromInfo_hg38"
    hgnc_ref_file="$hgnc_gencode_hg38"
fi
 
declare -x python_use
declare -x tabix_use
declare -x Giggle
declare -x bgzip_use

tag=X5689.1
output_dir=/project/wang4/FILER2/Annotationtracks/NIAGADS/NG00130
datestamp_for_temp=${datestamp_for_temp:-$(date +%m%d%y_%H%M%S)}

temp_dir=/mnt/website-data/tmp/carterlu/hipFG_temp/NG00130/${datestamp_for_temp}
temp_dir_no_date=/mnt/website-data/tmp/carterlu/hipFG_temp/NG00130

scripts_dir=$hipFG_root/src
MAX_RAM=${MAX_RAM:-5000}

mkdir -p $temp_dir
mkdir -p ${temp_dir}/sample_logs


# Redirect to stdout and err to the sample logs
echo "Running $(realpath $0)" > ${temp_dir}/sample_logs/sample_log_${tag}_stdout.log
cat $(realpath $0) >> ${temp_dir}/sample_logs/sample_log_${tag}_stdout.log
sed -i 's/^/## /' ${temp_dir}/sample_logs/sample_log_${tag}_stdout.log
echo -e "
---------
" >> ${temp_dir}/sample_logs/sample_log_${tag}_stdout.log

exec 3>&1
exec 4>&2
exec > >(tee -a ${temp_dir}/sample_logs/sample_log_${tag}_stdout.log)
exec 2> >(tee -a ${temp_dir}/sample_logs/sample_log_${tag}_stderr.log >&2)

declare -x scripts_dir
declare -x MAX_RAM
echo -e "Running sample $tag with hipFG version $(cat $hipFG_root/VERSION).\n"
start_time=$(date +%s)
call_script () {
    # before running the script, record the time and 
    in_script=$1
    date
    echo All arguments: "$@"
	
    prestep_time=$(date +%s)
	day_dur=$(echo "($prestep_time-$start_time)/(3600*24)" | bc) # automatically rounds down
    hr_dur=$(echo "(($prestep_time-$start_time)/3600)%24" | bc | xargs printf "%02d")
    min_dur=$(echo "(($prestep_time-$start_time)/60)%60" | bc | xargs printf "%02d")
    sec_dur=$(echo "(($prestep_time-$start_time))%60" | bc | xargs printf "%02d")
    echo PRE-STEP TOTAL ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur

	## print description for this script
	grep SCRIPT_DESCRIPTION $in_script
	
    ## run the script with args as intended.
    bash "$@"
    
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
}
call_script $scripts_dir/unzip_input.sh "/mnt/ebs/jackal/FILER2/hipFG_inputs/NG00130/X5689.1_CSF_meta_1.TBL.with_maf.with_rsid.gz" $tag $temp_dir True "$chromInfo_ref_file" "none" "9" "10" "chromStart+1" "False" "True" "bed3+17_qtl" 1

call_script $scripts_dir/column_imputing_scripts/better_splitter.sh -i $temp_dir/.tmp_unzipped_input_${tag}.bed -o $temp_dir/.unzipped_input_after_split_${tag}.bed -c $chromInfo_ref_file -ts "0-0" "0-1" "0-2" "0-3" -dg ':' --is_base_one  --chromosome_idx "0-0" --chr_start "0-1"
mv $temp_dir/.unzipped_input_after_split_${tag}.bed $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed
rm $temp_dir/.tmp_unzipped_input_${tag}.bed

call_script $scripts_dir/column_imputing_scripts/sort_columns.sh $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed $temp_dir 13 $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed

call_script $scripts_dir/QC_scripts/compare_ref_to_dbSNP_chrPos.sh $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed $scripts_dir ${tag} $temp_dir $dbSNP_ref_file 13 6 11 12 "NR" 2 "NR" "NR" "NR" "false" "$samtools_use" "$reference_genome" "qtl" "false"
rm $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed

call_script $scripts_dir/column_imputing_scripts/gencode_annot.sh $temp_dir/.tmp_new_refs_alts_${tag}.bed ${tag} $temp_dir $hgnc_ref_file $hipFG_root/resources/hgnc_joined_cols.txt 8 "uniprot_id" 9 "10" "NR" "none" 1 0 "none"
call_script $scripts_dir/column_imputing_scripts/get_FDRs.sh $temp_dir/.tmp_new_refs_alts_${tag}.bed ${tag} $scripts_dir 4 6 "raise10" $temp_dir


call_script $scripts_dir/column_imputing_scripts/join_multi_cols.sh $temp_dir/.tmp_new_refs_alts_${tag}.bed $temp_dir/.new_hgnc_cols_${tag}.bed $temp_dir/.tmp_all_fdrs_${tag}.txt $temp_dir/.unzipped_input_preformat_${tag}.bed
rm $temp_dir/.tmp_new_refs_alts_${tag}.bed
rm $temp_dir/.tmp_all_fdrs_${tag}.txt
rm $temp_dir/.new_hgnc_cols_${tag}.bed

call_script $temp_dir_no_date/awk_script_${tag}.sh $temp_dir/.unzipped_input_preformat_${tag}.bed $temp_dir/formatted_output_${tag}.bed

rm $temp_dir/.unzipped_input_preformat_${tag}.bed

call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh $temp_dir/formatted_output_${tag}.bed $temp_dir "${tag}" 5 nominally_significant 0.05
mv $temp_dir/formatted_output_${tag}.bed $temp_dir/formatted_output_${tag}_all.bed

call_script $scripts_dir/wrapup_scripts/final_sort.sh $temp_dir/formatted_output_${tag}_all.bed $temp_dir 17 $temp_dir/formatted_output_${tag}_all.bed "chrom+chromStart+chromEnd+variant_id+pval+target_strand+ref+alt+target_gene_symbol+target_ensembl_id+target+z_score_non_ref+beta_non_ref+beta_se_non_ref+FDR+non_ref_af+qtl_dist_to_target+QC_info+target_info+user_input"
call_script $scripts_dir/wrapup_scripts/final_sort.sh $temp_dir/formatted_output_${tag}_nominally_significant.bed $temp_dir 17 $temp_dir/formatted_output_${tag}_nominally_significant.bed "chrom+chromStart+chromEnd+variant_id+pval+target_strand+ref+alt+target_gene_symbol+target_ensembl_id+target+z_score_non_ref+beta_non_ref+beta_se_non_ref+FDR+non_ref_af+qtl_dist_to_target+QC_info+target_info+user_input"

call_script $scripts_dir/wrapup_scripts/gzip_final.sh $temp_dir/formatted_output_${tag}_all.bed $temp_dir/formatted_output_${tag}_all.bed.gz
call_script $scripts_dir/wrapup_scripts/gzip_final.sh $temp_dir/formatted_output_${tag}_nominally_significant.bed $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz

call_script $scripts_dir/wrapup_scripts/tabix_on_zipped.sh $temp_dir/formatted_output_${tag}_all.bed.gz
call_script $scripts_dir/wrapup_scripts/tabix_on_zipped.sh $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz

rm $temp_dir/formatted_output_${tag}_all.bed
rm $temp_dir/formatted_output_${tag}_nominally_significant.bed

mkdir -p $output_dir/pQTL/all/bed3plus17_qtl/hg38
mkdir -p $output_dir/pQTL/nominally_significant/bed3plus17_qtl/hg38

echo mv $temp_dir/formatted_output_${tag}_all.bed.gz $output_dir/pQTL/all/bed3plus17_qtl/hg38
mv $temp_dir/formatted_output_${tag}_all.bed.gz $output_dir/pQTL/all/bed3plus17_qtl/hg38
echo mv $temp_dir/formatted_output_${tag}_all.bed.gz.tbi $output_dir/pQTL/all/bed3plus17_qtl/hg38
mv $temp_dir/formatted_output_${tag}_all.bed.gz.tbi $output_dir/pQTL/all/bed3plus17_qtl/hg38
echo mv $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz $output_dir/pQTL/nominally_significant/bed3plus17_qtl/hg38
mv $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz $output_dir/pQTL/nominally_significant/bed3plus17_qtl/hg38
echo mv $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz.tbi $output_dir/pQTL/nominally_significant/bed3plus17_qtl/hg38
mv $temp_dir/formatted_output_${tag}_nominally_significant.bed.gz.tbi $output_dir/pQTL/nominally_significant/bed3plus17_qtl/hg38

echo "Simple MDT provided! Skipping metadata steps."

current_time=$(date +%s)
elapsed=$(echo "($current_time-$start_time)" | bc)
day_dur=$(echo "($current_time-$start_time)/(3600*24)" | bc) # automatically rounds down
hr_dur=$(echo "(($current_time-$start_time)/3600)%24" | bc | xargs printf "%02d")
min_dur=$(echo "(($current_time-$start_time)/60)%60" | bc | xargs printf "%02d")
sec_dur=$(echo "(($current_time-$start_time))%60" | bc | xargs printf "%02d")

## print the formatted time calculated above
echo ***FINAL ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur

exec 1>&3
exec 2>&4
