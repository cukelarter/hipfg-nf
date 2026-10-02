/*
	Test local parameterization
	E.g. whether or not parameters localize per channel or are applied to the full process
*/
def get_run_params() {
	return "test"
	params.fart_clap=true
}
params.run_foo = true
process FOO {

	input: 
	val(tag)

	script:
	"""
	echo "${get_run_params()}"
	"""
}

workflow {
	get_run_params()
	input_ch = channel.fromPath("pipeline_input.csv")
		.splitCsv(header:true)
		.map { row -> tuple(row.tag,file(row.input_filepath)) } 
	if (params.run_foo) {
		FOO(input_ch)
	}

}