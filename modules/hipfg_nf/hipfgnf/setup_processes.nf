/*
 	* Module: hipfg_nf/hipfgnf
	Translate hipFG auto pipeline to NextFlow format
	Focusing on bare-bones implementation with minimal changes
	Expansion later, once one file is able to run to completion
*/

process GENERATE_SCRIPTS {
	// Note: We need to push the config in with the input parameters, maybe there is a better way (?)
	// stageInMode 'copy'
	publishDir ".temp", mode: "copy" //,pattern: "*.bed"

	input:
	tuple val(tag), path(input_file), path(config), path(mdt), path(params_toml), val(simple_mdt), val(verbose), val(sample_line)

	output:
	tuple val(tag), path("${input_file}"), file("run_config.sh"), file("awk_script*")

	script:
	"""
	set -x
	uv run --project ${workflow.projectDir}/bin/hipfg/ generate-scripts --mdt ${mdt} --params_toml ${params_toml} --sample_line ${sample_line} --nextflow true --simple_mdt ${simple_mdt} --verbose ${verbose}
	cp hipfg_logs/log ${workflow.projectDir}/hipfg_logs/06_gen_config.log
	"""

}

/*
	OLD - (pre-10/2026)
*/ 

process HIPFG_NF {
	// A different name would be good, this does a lot of things
	// mostly related to setup
	// publishDir "00_hipfg_temp", mode:"copy"

	input:
	tuple val(fileid), val(cell_type), val(biosample_type), path(input_file), val(output_directory), val(temp_directory), file(init_config), file(file_config)

	output:
	tuple val("${fileid}"), file("${fileid}_input_dict.txt"), file("${fileid}_config_dict.txt"), file("${input_file}")

	script:
	"""
	${params.scripts_dir}/hipFG_nf.py --fileid ${fileid} --cell_type ${cell_type} --biosample_type ${biosample_type} --input_file ${input_file} --output_directory "00_out" --temp_directory "temp" --init_config ${init_config} --file_config ${file_config}
	"""
}

process WRITE_AWK_NF {
	// Write awk script
	// publishDir "00_awk_scripts", mode:"copy"

	input:
	tuple val(fileid), file(input_dict), file(config_dict), file(input_file)

	output:
	// new_config_dict, scripts_required, 						ak_dict, header_idx_dict, header_idx_dict_full
	// tuple val("${fileid}"), file("${fileid}_input_dict.txt"), file("${fileid}_config_dict.json"), file("${fileid}_scripts_required_list.txt"), file("temp/awk_script_${fileid}.sh"), file("${fileid}_header_idx_dict.json"), file("${fileid}_header_idx_full_dict.json")
	tuple val("${fileid}"), file("${fileid}_input_dict.txt"), file("${fileid}_config_dict.json"), file("${fileid}_scripts_required_list.txt"), file("${fileid}_dict_to_use_dict.json"), file("${fileid}_header_idx_dict.json"), file("${fileid}_header_idx_full_dict.json")

	script:
	"""
	mkdir temp
	${params.scripts_dir}/write_awk_nf.py --config_dict ${config_dict} --input_df ${input_dict} --is_simple_mdt ${params.is_simple_mdt}
	# rename with fileid
	mv config_dict.json ${fileid}_config_dict.json
	mv scripts_required_list.txt ${fileid}_scripts_required_list.txt
	mv header_idx_dict.json ${fileid}_header_idx_dict.json
	mv dict_to_use_dict.json ${fileid}_dict_to_use_dict.json
	mv header_idx_full_dict.json ${fileid}_header_idx_full_dict.json
	cp temp/awk_script_${fileid}.sh ${workflow.projectDir}/awk_scripts/awk_script_${fileid}.sh

	"""
}

process SELECT_SCRIPTS {
	// originally meant to generate auto_pipeline
	// Will restructure to instead extract into a NF config file
	publishDir "task_params", mode:"copy"

	input:
	tuple val(fileid), file(input_dict), file(config_dict), file(scripts_required), file(awk_dict), file(header_idx_dict), file(header_idx_dict_full)

	output:
	tuple val("${fileid}"), file("${fileid}_task_params_external.json") //, file("${fileid}_task_params_external_raw.json") //, file("${fileid}_task_params.json"),  file("${fileid}_input_args.txt"), file("${fileid}_output_args.txt")

	script:
	"""
	mkdir temp
    ${params.scripts_dir}/select_scripts_nf.py ${input_dict} ${config_dict} ${awk_dict} ${header_idx_dict} ${header_idx_dict_full} ${scripts_required} ${params.for_filer} ${params.is_simple_mdt}
	mv task_params.json ${fileid}_task_params.json
	mv task_params_external.json ${fileid}_task_params_external.json
	mv task_params_external_raw.json ${fileid}_task_params_external_raw.json
	mv input_args.txt ${fileid}_input_args.txt
	mv output_args.txt ${fileid}_output_args.txt

	"""

}