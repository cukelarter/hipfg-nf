/*
 * Pipeline parameters
*/
include { GENERATE_SCRIPTS } from './modules/hipfg_nf/hipfgnf/setup_processes'

params {
    mdt: Path = './input/mdt_luke_local.tsv' // temporary default
	input_dir: Path = './input/'
	input_backend_config: Path = './input/env_vars_test_eqtl.sh'
	params_toml: Path = './input/resource-params_relative.toml'
}

workflow {
	// Generate Processing Order/Plans
	main:
	// Alternative: build a "channel" that is really just channeling the row index to be read by generate_scripts
	def n_samples=params.mdt.countLines()
	rows_ch = channel
		.fromPath(file(params.mdt))
		.splitCsv(header: true, sep: '\t')
		.map { row -> tuple(file("${params.input_dir}/${row.'Input file'}"), file("${params.input_dir}/${row.'File config'}"), file(params.mdt), file(params.params_toml)) }
		.merge( channel.of(2..n_samples) )
	rows_ch.view()

	GENERATE_SCRIPTS(rows_ch)

}
