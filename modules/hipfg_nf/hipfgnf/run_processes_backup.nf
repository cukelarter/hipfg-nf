/*
 	* Module: hipfg_nf/hipfgnf
	Translate hipFG auto pipeline to NextFlow format
	Focusing on parameterized implementation
*/

process UNZIP_INPUT {
	// First step, unzip the input file
	// publishDir "temp", mode: 'copy' //,pattern: "*.bed"

	// Copy input files into temp directory, compared to default of symbolic links
	stageInMode 'copy'

	input:
	tuple val(tag), path(input_file), path(run_params_file)

	output:
	tuple val(tag), path("tmp_unzipped_input_${tag}.bed")

	script:
	"""
	set -x			# logging
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} unzip_input)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	export chromInfo_ref_file=${params.chromInfo_ref_file}
	# now run!
	run_params=\$(echo \$task_inputs | envsubst)
	bash ${params.scripts_dir}/unzip_input.sh \$run_params
	# logging
	mkdir -p ${workflow.projectDir}/logs/${tag}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_01_unzip-input.log
	"""

}

process SPLITTER {
	// Split
	// NOT PARAMETERIZED YET!! SOME THINGS ARE MISSING!!!
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_temp_input), path(run_params_file)

	output:
	tuple val(tag), path("unzipped_input_w_chr_pos_${tag}.bed")

	script:
	"""
	set -x
	# now run!
	python ${params.scripts_dir}/column_imputing_scripts/better_splitter.py -i ${unzipped_temp_input} -o ./unzipped_input_after_split_${tag}.bed -c ${params.chromInfo_ref_file} -ts "0-0" "0-1" "0-2" "0-3" -dg ':' --is_base_one  --chromosome_idx "0-0" --chr_start "0-1"
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_02_splitter.log
	mv ./unzipped_input_after_split_${tag}.bed ./unzipped_input_w_chr_pos_${tag}.bed
		"""
}

process SORT_COLUMNS {
	// Sort columns, duh
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_split_input), path(run_params_file)

	output:
	tuple val(tag), path("unzipped_input_w_chr_pos_${tag}.bed")

	script:
	"""
	set -x
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} sort_columns)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	run_params=\$(echo \$task_inputs | envsubst)
	bash ${params.scripts_dir}/column_imputing_scripts/sort_columns.sh \$run_params
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_03_sort-columns.log
	"""
}

process COMPARE_REF_TO_DBSNP_CHRPOS {
	// mouthful of a name, but DBSNP lookup and drop unfound variants
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_w_chr_pos), path(run_params_file)

	output:
	tuple val(tag), path("tmp_new_refs_alts_${tag}.bed")

	script:
	"""
	set -x
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} compare_ref_to_dbSNP_chrPos)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	export dbSNP_ref_file=${params.dbSNP_ref_file}
	export samtools_use=${params.samtools_use}
	export reference_genome=${params.reference_genome}
	export scripts_dir=${params.scripts_dir}
	run_params=\$(echo \$task_inputs | envsubst)

	bash ${params.scripts_dir}/QC_scripts/compare_ref_to_dbSNP_chrPos.sh \$run_params
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_04_compare-ref-to-dbsnp-chrpos.log
	"""
}

process GENCODE_ANNOT {
	// mouthful of a name, but DBSNP lookup and drop unfound variants
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts), path(run_params_file)

	output:
	tuple val(tag), path("new_hgnc_cols_${tag}.bed")

	script:
	"""
	set -x
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} gencode_annot)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	export hgnc_ref_file=${params.hgnc_ref_file}
	export hipFG_root=${params.hipFG_root}
	run_params=\$(echo \$task_inputs | envsubst)
	bash ${params.scripts_dir}/column_imputing_scripts/gencode_annot.sh \$run_params
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_05_gencode-annot.log
	"""
}

process GET_FDRS {
	// Calculate FDRs
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts), path(run_params_file)

	output:
	tuple val(tag), path("tmp_all_fdrs_${tag}.txt")

	script:
	"""
	set -x
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} get_fdr)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	export scripts_dir=${params.scripts_dir}
	run_params=\$(echo \$task_inputs | envsubst)
	bash ${params.scripts_dir}/column_imputing_scripts/get_FDRs.sh \$run_params
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_06_get-fdrs.log
	"""
}

process JOIN_MULTI_COLS {
	// Calculate FDRs
	// publishDir "temp", mode: 'copy'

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
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_preformat)

	output:
	tuple val(tag), path("formatted_output_${tag}.bed")

	script:
	"""
	set -x
	cp /mnt/ebs/jackal/users/carterlu/hipFG_nextflow/auto_pipeline_nf/awk_scripts/awk_script_${tag}.sh .
	bash ${workflow.projectDir}/awk_scripts/awk_script_${tag}.sh ${unzipped_input_preformat} ./formatted_output_${tag}.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_08_run-awk-script.log
	"""
}

process FILTER_BY_FDR {
	// run awk script, which is generated separately in hipFG command
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output), path(run_params_file)

	output:
	tuple val(tag), path("formatted_output_${tag}_all.bed"), path("formatted_output_${tag}_${params.signif_level}.bed")

	script:
	"""
	set -x
	# get task inputs
	task_inputs=\$(${params.scripts_dir}/read_json_params_nf.py ${run_params_file} filter_by_fdr_nominal)
	# define inputs to be filled, function-specific
	export tag=${tag}
	export temp_dir=.
	run_params=\$(echo \$task_inputs | envsubst)
	bash ${params.scripts_dir}/wrapup_scripts/filter_by_fdr.sh \$run_params
	# rename original to all
	mv formatted_output_${tag}.bed formatted_output_${tag}_all.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_09_filter-by-fdr.log
	"""
}

process FINAL_SORT {
	// final sort, based on defined column definitions
	// publishDir "temp", mode: 'copy'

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
	# pulling from script to run directly within this process
	${params.bgzip_use} ${formatted_output} --force --stdout > ${formatted_output}.gz
	${params.bgzip_use} ${formatted_output_signif} --force --stdout > ${formatted_output_signif}.gz
	${params.tabix_use} -p bed -0 ${formatted_output}.gz
	${params.tabix_use} -p bed -0 ${formatted_output_signif}.gz
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_11_zip-and-tabix.log
	"""
}