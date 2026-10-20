/*
 * Pipeline parameters
*/

params {
    mdt: Path = './input/mdt_luke_local.tsv' // temporary default
	input_dir: Path = './input/'
	input_backend_config: Path = './input/env_vars_test_eqtl.sh'
	params_toml: Path = './input/resource-params_relative.toml'
}

/*
* for now a trivial process that returns the file, to practice interpreting it as output
 */
process getConfig {
	input:
	path mdt
	path provided_config

	output:
	path "run_config.sh"

	script:
	"""
	echo ${mdt}
	cp "${provided_config}" run_config.sh
	"""
}

/*
* generate the required scripts using a local version of hipFG
*/

process GENERATE_SCRIPTS {
	// Note: We need to push the config in with the input parameters, maybe there is a better way (?)
	// stageInMode 'copy'
	// publishDir "temp", mode: "copy" //,pattern: "*.bed"

	input:
	tuple path(input_file), path(config), path(mdt), path(params_toml), val(sample_line)

	output:
	path "temp/run_config.sh"

	script:
	"""
	set -x
	uv run --project ${workflow.projectDir}/bin/hipfg/ generate-scripts --mdt ${mdt} --params_toml ${params_toml} --sample_line ${sample_line} --nextflow true
	cp hipfg_logs/log ${workflow.projectDir}/hipfg_logs/06_gen_config.log
	"""

}

process generateConfig {
	// publishDir "temp", mode: "copy" //,pattern: "*.bed"

	input:
	path mdt
	path params_toml
	// String extra_args

	output:
	path "run_config.sh"

	script:
	"""
	${workflow.projectDir}/bin/hipFG/src/hipfg.py --mdt ${mdt} --params_toml ${params_toml} --nextflow true
	"""

}
/*
* run the unzip_input script using just the 
*/
process unzipInput {
	input:
	path backend_config

	output:
	path "tmp_unzipped_input.bed"

	script:
	"""
	bash ${workflow.projectDir}/bin/hipFG/src/unzip_input.sh ${backend_config}
	"""
}

process betterSplitter {
	input:
	path unzippedInput
	path backend_config
	val required_scripts_dict

	output:
	path "unzipped_input_after_split.bed"

	script:
	"""
	bash better_splitter.sh ${unzippedInput} ${backend_config}
	"""
}

workflow {
	// Generate Processing Order/Plans
	main:
	// TODO: This split is specific to row data, but may be too narrowly defined and colnames must be exact-typed
	// rows_ch = channel
    //     .fromPath(params.mdt)
    //     .splitCsv(header: true, sep: '\t')
    //     .map { row -> tuple(row.fileid,file(row.input_filepath),file(row.file_config),file(row.output_directory))}
	// rows_ch.view()

	// Alternative: build a "channel" that is really just channeling the row index to be read by generate_scripts
	def n_samples=params.mdt.countLines()
	rows_ch = channel
		.fromPath(file(params.mdt))
		.splitCsv(header: true, sep: '\t')
		.map { row -> tuple(file("${params.input_dir}/${row.'Input file'}"), file("${params.input_dir}/${row.'File config'}"), file(params.mdt), file(params.params_toml)) }
		.merge( channel.of(2..n_samples) )
	rows_ch.view()

	GENERATE_SCRIPTS(rows_ch)

	// Previous use cases
    // generateConfig(rows_ch, params.params_toml)
	// generateConfig(params.mdt, params.params_toml)
	// generateConfig.out.view()

	// unzipInput(generateConfig.out)
	// publish:
	// backend_config = generateConfig.out
}

// output {
// 	backend_config {
// 		path { "run_config.sh" }
// 	}
// }

