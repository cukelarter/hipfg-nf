/*
 * Pipeline parameters
*/
include { QTL_WORKFLOW; GWAS_WORKFLOW; CHROMATIN_LOOPS_WORKFLOW; INTERVALS_WORKFLOW
		} from './modules/hipfg_nf/hipfgnf/subworkflows'

include { GENERATE_SCRIPTS } from './modules/hipfg_nf/hipfgnf/setup_processes'

params {
    mdt: Path = './input/mdt_luke_local.tsv' // temporary default
	// params_toml: Path = './input/resource-params_luke.toml'
	simple_mdt: String = "true"
	verbose: String = "false"
}

/* 
* helper function to resolve absolute vs relative paths
* assumes pathing is routing to MDT-CONTAINING DIRECTORY
*/
def resolvePath(String p) {
    (new File(p).isAbsolute() || p.contains('://')) ? file(p) : file("${params.mdt}").parent.resolve(p)
}
/*
* helper function to resolve if a specific process should be completed
*/
def check_process_required(config_path, String key) {
    def prefix = key + "_script_required" + '='
    def line = config_path.readLines().find { line -> line.startsWith(prefix) }
    if (line == null) return null
    return line.substring(prefix.length()).replaceAll('^"|"$', '')
}

def check_workflow_required(config_path, String key) {
    def prefix = key + "_workflow_required" + '='
    def line = config_path.readLines().find { line -> line.startsWith(prefix) }
    if (line == null) return null
    return line.substring(prefix.length()).replaceAll('^"|"$', '')
}

def branch_for_step(input_ch, step_name) {
    return input_ch.branch { _fileid, _input_file, file_config, _log ->
        required: check_process_required(file_config, step_name) == "1"
        other: true
    }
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
			file(params.params_toml),
			params.simple_mdt,
			params.verbose) 
		}
		.merge( channel.of(2..n_samples) )

	GENERATE_SCRIPTS(rows_ch)

	branches = GENERATE_SCRIPTS.out.branch { _fileid, _input_file, file_config, _log ->
        qtl_workflow: check_workflow_required(file_config, "qtl") == "1"
        gwas_workflow: check_workflow_required(file_config, "gwas") == "1"
        cc_workflow: check_workflow_required(file_config, "cc") == "1"
        other: true
    }

	branches.qtl_workflow.view()
	QTL_CHANNEL = QTL_WORKFLOW(branches.qtl_workflow)
	GWAS_CHANNEL = GWAS_WORKFLOW(branches.gwas_workflow)
	CHROMATIN_LOOPS_CHANNEL = CHROMATIN_LOOPS_WORKFLOW(branches.cc_workflow)
	INTERVALS_CHANNEL = INTERVALS_WORKFLOW(branches.other)

	publish:
	out_files = QTL_CHANNEL.mix(GWAS_CHANNEL).mix(CHROMATIN_LOOPS_CHANNEL).mix(INTERVALS_CHANNEL)
}

output {
    out_files {
        path 'test_output'
    }
}
