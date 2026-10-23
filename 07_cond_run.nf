/*
 * Pipeline parameters
*/
include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS } from './modules/hipfg_nf/hipfgnf/run_processes'

include { GENERATE_SCRIPTS } from './modules/hipfg_nf/hipfgnf/setup_processes'

params {
    mdt: Path = './input/mdt_luke_local.tsv' // temporary default
	params_toml: Path = './input/resource-params_luke.toml'
}

/* 
* helper function to resolve absolute vs relative paths
* assumes pathing is routing to MDT-CONTAINING DIRECTORY
*/
def resolvePath(String p) {
    (new File(p).isAbsolute() || p.contains('://')) ? file(p) : file("${params.mdt}").parent.resolve(p)
}

workflow {
	// Generate Processing Order/Plans
	main:
	

	// Alternative: build a "channel" that is really just channeling the row index to be read by generate_scripts
	def n_samples=params.mdt.countLines()
	rows_ch = channel
		.fromPath(file(params.mdt))
		.splitCsv(header: true, sep: '\t')
		.map { row -> tuple(
			"${row.FileID}",
			file(resolvePath("${row.'Input file'}")), 
			file(resolvePath("${row.'File config'}")), 
			file(params.mdt), 
			file(params.params_toml)) 
		}
		.merge( channel.of(2..n_samples) )
	rows_ch.view()

	GENERATE_SCRIPTS(rows_ch)
	// output: [tag, infile, run_config, awk]
	// DROP awk for now, and add back later when required
	run_ch=GENERATE_SCRIPTS.out
		.map {
			fileid,input_file,file_config,awk -> 
			tuple(fileid,input_file,file_config)
		}
	run_ch.view()

	UNZIP_INPUT(run_ch)
	UNZIP_INPUT.out.view()

	SPLITTER(UNZIP_INPUT.out)
	SPLITTER.out.view()

	SORT_COLUMNS(SPLITTER.out)
	SORT_COLUMNS.out.view()

}

