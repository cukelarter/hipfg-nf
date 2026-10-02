/*
 	* Module: hipfg_nf/hipfgnf
	Translate hipFG auto pipeline to NextFlow format
	Focusing on bare-bones implementation with minimal changes
	Expansion later, once one file is able to run to completion
*/

process UNZIP_INPUT {
	// First step, unzip the input file
	// publishDir "temp", mode: 'copy' //,pattern: "*.bed"

	input:
	tuple val(tag), path(input_file)

	output:
	tuple val(tag), path("tmp_unzipped_input_${tag}.bed")

	script:
	"""
	set -x			# logging
	mkdir -p input
	cp ${params.input_dir}/${input_file} input/
	bash ${params.scripts_dir}/unzip_input.sh input/${input_file} ${tag} . ${params.has_header} ${params.chromInfo_ref_file} ${params.filter_string} ${params.input_chr_col} ${params.input_pos_col} ${params.pos_end_col} ${params.chr_is_num} ${params.is_base_one} ${params.bed_format} ${params.force_no_chr_col}
	# logging
	mkdir -p ${workflow.projectDir}/logs/${tag}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_01_unzip-input.log
	"""
}

process SPLITTER {
	// Split
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_temp_input)

	output:
	tuple val(tag), path("unzipped_input_after_split_${tag}.bed")

	script:
	"""
	set -x
	python ${params.scripts_dir}/column_imputing_scripts/better_splitter.py -i ${unzipped_temp_input} -o ./unzipped_input_after_split_${tag}.bed -c ${params.chromInfo_ref_file} -ts "0-0" "0-1" "0-2" "0-3" -dg ':' --is_base_one  --chromosome_idx "0-0" --chr_start "0-1"
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_02_splitter.log
	"""
}

process SORT_COLUMNS {
	// Sort columns, duh
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_split_input)

	output:
	tuple val(tag), path("unzipped_input_w_chr_pos_${tag}.bed")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/column_imputing_scripts/sort_columns.sh ${unzipped_split_input} . ${params.var_pos_col} ./unzipped_input_w_chr_pos_${tag}.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_03_sort-columns.log
	"""
}

process COMPARE_REF_TO_DBSNP_CHRPOS {
	// mouthful of a name, but DBSNP lookup and drop unfound variants
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_w_chr_pos)

	output:
	tuple val(tag), path("tmp_new_refs_alts_${tag}.bed")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/QC_scripts/compare_ref_to_dbSNP_chrPos.sh ${unzipped_input_w_chr_pos} ${params.scripts_dir} ${tag} . ${params.dbSNP_ref_file} ${params.var_pos_col} ${params.dbsnp_compare_target_col} ${params.allele1_col} ${params.allele2_col} "NR" ${params.tested_allele_col} "NR" "NR" "NR" "false" ${params.samtools_use} ${params.reference_genome} ${params.run_mode} "false"
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_04_compare-ref-to-dbsnp-chrpos.log
	"""
}

process GENCODE_ANNOT {
	// mouthful of a name, but DBSNP lookup and drop unfound variants
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts)

	output:
	tuple val(tag), path("new_hgnc_cols_${tag}.bed")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/column_imputing_scripts/gencode_annot.sh ${tmp_new_refs_alts} ${tag} . ${params.hgnc_ref_file} ${params.hipFG_root}/resources/hgnc_joined_cols.txt ${params.gencode_annot_target_col} ${params.gencode_annot_target_type} ${params.qtl_chr_col} ${params.qtl_start_col} "NR" "none" 1 0 "none"
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_05_gencode-annot.log
	"""
}

process GET_FDRS {
	// Calculate FDRs
	publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts)

	output:
	tuple val(tag), path("tmp_all_fdrs_${tag}.txt")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/column_imputing_scripts/get_FDRs.sh ${tmp_new_refs_alts} ${tag} ${params.scripts_dir} ${params.qtl_pval_col} ${params.qtl_gene_col} ${params.pval_strat} .
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_06_get-fdrs.log
	"""
}

process JOIN_MULTI_COLS {
	// Calculate FDRs
	publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts), path(new_hgnc_cols), path(tmp_all_fdrs)
	// tuple val(tag), path(files_to_join) // mutli-file join

	output:
	tuple val(tag), path("unzipped_input_preformat_${tag}.bed")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/column_imputing_scripts/join_multi_cols.sh ${tmp_new_refs_alts} ${new_hgnc_cols} ${tmp_all_fdrs} ./unzipped_input_preformat_${tag}.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_07_join-multi-cols.log
	"""
	// bash ${params.scripts_dir}/column_imputing_scripts/join_multi_cols.sh ${files_to_join} ./unzipped_input_preformat_${tag}.bed
}

process RUN_AWK_SCRIPT {
	// run awk script, which is generated separately in hipFG command
	publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_preformat)

	output:
	tuple val(tag), path("formatted_output_${tag}_all.bed")

	script:
	"""
	set -x
	cp /mnt/ebs/jackal/users/carterlu/hipFG_nextflow/auto_pipeline_nf/ref/awk_script_${tag}.sh .
	bash awk_script_${tag}.sh ${unzipped_input_preformat} ./formatted_output_${tag}_all.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_08_run-awk-script.log
	"""
}

process FILTER_BY_FDR {
	// run awk script, which is generated separately in hipFG command
	publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output)

	output:
	tuple val(tag), path("formatted_output_${tag}_${params.results_out_level}.bed")

	script:
	"""
	set -x
	bash ${params.scripts_dir}/wrapup_scripts/filter_by_fdr.sh ${formatted_output} ./ "${tag}" ${params.results_fdr_col} ${params.results_out_level} ${params.results_fdr_cutoff}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_09_filter-by-fdr.log
	"""
}

process FINAL_SORT {
	// final sort, based on defined column definitions
	publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output), path(formatted_output_signif)

	output:
	tuple val(tag), path("${formatted_output}"), path("${formatted_output_signif}")


	script:
	"""
	set -x
	bash ${params.scripts_dir}/wrapup_scripts/final_sort.sh ${formatted_output} . ${params.final_sort_strand_col} ${formatted_output} ${params.final_sort_col_order}
	bash ${params.scripts_dir}/wrapup_scripts/final_sort.sh ${formatted_output_signif}  . ${params.final_sort_strand_col} ${formatted_output_signif} ${params.final_sort_col_order}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_10_final-sort.log
	"""

}

process ZIP_AND_TABIX {
	// zip the files, and index them with tabix
	publishDir "final_results", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output), path(formatted_output_signif)

	output:
	tuple val(tag), path("${formatted_output}.gz"), path("${formatted_output_signif}.gz"), path("${formatted_output}.gz.tbi"), path("${formatted_output_signif}.gz.tbi")

	script:
	"""
	set -x
	# original script parameters from auto_pipeline
	# bash ${params.scripts_dir}/wrapup_scripts/gzip_final.sh ${formatted_output} ${formatted_output}.gz
	# bash ${params.scripts_dir}/wrapup_scripts/gzip_final.sh ${formatted_output_signif} ${formatted_output_signif}.gz
	# bash ${params.scripts_dir}/wrapup_scripts/tabix_on_zipped.sh ${formatted_output}.gz
	# bash ${params.scripts_dir}/wrapup_scripts/tabix_on_zipped.sh ${formatted_output_signif}.gz
	# pulling from script to run directly within this process
	${params.bgzip_use} ${formatted_output} --force --stdout > ${formatted_output}.gz
	${params.bgzip_use} ${formatted_output_signif} --force --stdout > ${formatted_output_signif}.gz
	${params.tabix_use} -p bed -0 ${formatted_output}.gz
	${params.tabix_use} -p bed -0 ${formatted_output_signif}.gz
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_11_zip-and-tabix.log
	"""
}