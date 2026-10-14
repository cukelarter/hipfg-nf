#!/bin/bash

SCRIPT_DESCRIPTION="unzip_input.sh: Take the raw input file and unzip it into the specified temporary directory. If it is specified to have a header, remove it during the unzipping. Remove often problematic EOL symbol \r. Allow one on-the-fly filter and report number of records removed this way. "

if [ $# == 1 ]; then
	script_config=$1

    this_script_base=$(basename $0)
    this_script_base=${this_script_base%.sh}_var_
    while read line; do 
		new_var_name=$(echo "${line}" | cut -d'=' -f1)
        if [[ ${new_var_name} != "${this_script_base}"* ]]; then continue; fi
		
        new_var_name=${new_var_name#$this_script_base}
    
        new_value=$(echo "${line}" | cut -d'=' -f2-)

        declare ${new_var_name}="$(echo ${new_value} | sed 's@\"@@g')"
	done < $script_config

else
    input_file="$1"
	tag=$2
	temp_dir=$3
	has_header=$4
	chromInfo_file="$5"
	filter_string="$6"
	chr_col=$7
	pos_col=$8
	posEnd_col=$9
	targetChr_col=${10}
	targetPos_col=${11}
	targetPosEnd_col=${12}
	chr_is_num=${13}
	is_base_one=${14} # if data is 0-based, need to add 1 before lookup
	bed_format="${15}"
	force_no_chr_col="${16}"
fi

has_header=$(echo $has_header | tr '[:upper:]' '[:lower:]')

test_zipped=$(file "$input_file" -b | grep "gzip" -c)

expected_nf=$(if [ $test_zipped -eq 1 ]; then gunzip -c "$input_file"; else cat "$input_file"; fi | head -n 1 | awk 'BEGIN{FS="\t"}{print NF}')

function get_md5(){
	if command -v md5sum >/dev/null 2>&1; then
		my_md5=$(md5sum "$1" | cut -d ' ' -f 1)
	elif command -v md5 >/dev/null 2>&1; then
		my_md5=$(md5 -q "$1")
	fi
	echo $my_md5
}

input_md5=$(get_md5 $(realpath $input_file))

echo -e "unzip_input.sh\tinput file\t${input_file}"
echo -e "unzip_input.sh\tinput file md5\t${input_md5}"

if [ $test_zipped -eq 1 ]; then gunzip -c "$input_file"; else cat "$input_file"; fi | 
	{ if [ $has_header = "t" ] || [ $has_header = "true" ]; then tail -n +2; else cat; fi } | 
	sed 's/\r//g' | 
	awk -v filter_string="$filter_string" -v chr_col=${chr_col} -v pos_col=${pos_col} -v posEnd_col=${posEnd_col} \
	-v targetChr_col=${targetChr_col} -v targetPos_col=${targetPos_col} -v targetPosEnd_col=${targetPosEnd_col} \
	-v chr_is_num="${chr_is_num}" -v is_base_one="${is_base_one}" \
	-v out_dir="${temp_dir}" -v tag="${tag}" -v bed_format="${bed_format}" -v expected_nf=${expected_nf} \
	-v force_no_chr_col=${force_no_chr_col} 'BEGIN{FS="\t"; OFS="\t"; num_removed=0;
		gsub("\\\\,", "COMMA", filter_string)
		split(filter_string, filterA, ",")
		filterNum=0
		if (filter_string != "none") {
			for (i in filterA) {
				filterNum+=1
				colNum=filterA[i]; gsub(/___.*/, "", colNum)
				filterVal=filterA[i]; gsub(/.*___/, "", filterVal)
				colFilters[colNum "-" filterNum]=filterVal
				removeCounter[colNum "-" filterNum]=0
			}
		}
		## assign each type of filter a different number, so if the same column has multiple filtering options they can still be tracked
		colFilters[ pos_col "-" filterNum+1]="special case: NONNUMERIC_POSITION"
		colFilters[ pos_col "-" filterNum+2]="special case: POSITION_OUTSIDE_CHROMOSOME"
		colFilters[ "NA-1"]="special case: UNEXPECTED_NUMBER_OF_COLUMNS"

		if (posEnd_col != "none") { colFilters[ posEnd_col "-" filterNum+1]="special case: NONNUMERIC_POSITION"; colFilters[ posEnd_col "-" filterNum+2]="special case: POSITION_OUTSIDE_CHROMOSOME"; removeCounter[posEnd_col "-" filterNum+1]=0; removeCounter[posEnd_col "-" filterNum+2]=0 }
		if (targetPos_col != "none") { colFilters[ targetPos_col "-" filterNum+1]="special case: NONNUMERIC_POSITION"; colFilters[ targetPos_col "-" filterNum+2]="special case: POSITION_OUTSIDE_CHROMOSOME"; removeCounter[targetPos_col "-" filterNum+1]=0; removeCounter[targetPos_col "-" filterNum+2]=0 }
		if (targetPosEnd_col != "none") { colFilters[ targetPosEnd_col "-" filterNum+1]="special case: NONNUMERIC_POSITION"; colFilters[ targetPosEnd_col "-" filterNum+2]="special case: POSITION_OUTSIDE_CHROMOSOME"; removeCounter[targetPosEnd_col "-" filterNum+1]=0; removeCounter[targetPosEnd_col "-" filterNum+2]=0 }

		colFilters[ chr_col "-" filterNum+3]="special case: UNEXPECTED_CHROMOSOME"
		if (targetChr_col != "none") { colFilters[ targetChr_col "-" filterNum+3]="special case: UNEXPECTED_CHROMOSOME"; removeCounter[targetChr_col "-" filterNum+3]=0 }

		removeCounter[pos_col "-" filterNum+1]=0
		removeCounter[pos_col "-" filterNum+2]=0
		removeCounter[chr_col "-" filterNum+3]=0
		removeCounter["NA-1"]=0
		
		num_kept=0
		
		###
		pos_add=0
		if ((tolower(is_base_one)!="true")&&(tolower(is_base_one)!="t")) { pos_add=1 }
		chr_skip=4
		if ((tolower(chr_is_num)=="true")||(tolower(chr_is_num)=="t")) { chr_skip=1 }
		
		get_chr_pos=0
		do_chr_pos_checks=0
		if ((bed_format=="bed3+17_qtl")||(bed_format=="bed3+11_gwas")) get_chr_pos=1
		
		## can overwrite assumption to get chr:pos
		if ((chr_col <= expected_nf) && (pos_col<= expected_nf)) { 
			do_chr_pos_checks=1
		} else {
			get_chr_pos=0
		}
		
		if (force_no_chr_col==1) get_chr_pos=0
		
		if (get_chr_pos==1) {
			out_file_valid=(out_dir "/.unzipped_input_w_chr_pos_" tag ".bed")
			out_file_invalid=(out_dir "/.unzipped_input_w_chr_pos_invalid_pos_" tag ".bed")
		} else {
			out_file_valid=(out_dir "/.tmp_unzipped_input_" tag ".bed")
			out_file_invalid=(out_dir "/.tmp_unzipped_input_invalid_pos_" tag ".bed")
		}
	}
	{
	if (FILENAME==ARGV[1]) chromEnds[$1]=$2
	
	if (FILENAME==ARGV[2]) {
		failsFilter=0
		failedBecause=0
		
		## do column-based filtered. e.g., if beta=0, remove.
		
		for (colNumPlusCount in colFilters) {
			split(colNumPlusCount, colNumA, "-")
			colNum=colNumA[1]
			if ($colNum == colFilters[colNumPlusCount]) { failsFilter=1; failedBecause=colNumPlusCount }
		}
		if (NF != expected_nf) {
			removeCounter["NA-1"]+=1
			failsFilter=1
		}

		if (failsFilter==0) {
			## if chr or position need to be extracted from a column, dont get chr:pos here.
			if (get_chr_pos==0) { 
				print $0 > out_file_valid
				num_kept+=1
				if (do_chr_pos_checks==0) next 
			}
			## if getting chr:pos here, also perform a number of checks
			position_okay=1
			chr=$chr_col
			pos=$pos_col
			
			## for chromatin loop data
			if (targetPos_col != "none" && targetPosEnd_col != "none") {
				targetPosStart=$targetPos_col
				targetPosEnd=$targetPosEnd_col
			}

			## before adding one, catch missing position (chromStart)
			if ((pos!~/^[0-9]+$/)) {
				position_okay=0
				## for flag NONNUMERIC_POSITION
				removeCounter[pos_col "-" filterNum+1]=removeCounter[pos_col "-" filterNum+1]+1
			}
			
			pos+=pos_add
			chr=substr(chr, chr_skip)
			
			if ((posEnd_col != "none")&&(posEnd_col!="chromStart+1")) { 
				posEnd=$posEnd_col
			} else {
				posEnd=pos+1
			}
			
			if ((pos > chromEnds[("chr" chr)]) || (pos<0) || (posEnd > chromEnds[("chr" chr)])) {
				position_okay=0
				## for flag "POSITION_OUTSIDE_CHROMOSOME"
				removeCounter[pos_col "-" filterNum+2]=removeCounter[pos_col "-" filterNum+2]+1
			}

			if (targetPos_col != "none" && targetPosEnd_col != "none") {
				if ((targetPosStart!~/^[0-9]+$/)) { position_okay=0; removeCounter[targetPos_col "-" filterNum+1]=removeCounter[targetPos_col "-" filterNum+1]+1 }
				if ((targetPosEnd!~/^[0-9]+$/)) { position_okay=0; removeCounter[targetPosEnd_col "-" filterNum+1]=removeCounter[targetPosEnd_col "-" filterNum+1]+1 }

				targetChr=$targetChr_col
				targetChr=substr(targetChr, chr_skip)

				if (!(("chr" targetChr) in chromEnds)) {
					position_okay=0
					removeCounter[targetChr_col "-" filterNum+3]=removeCounter[targetChr_col "-" filterNum+3]+1
				}

				if (targetPosStart > chromEnds[("chr" targetChr)] || (targetPosStart<0)) {
					position_okay=0
					removeCounter[targetPos_col "-" filterNum+2]=removeCounter[targetPos_col "-" filterNum+2]+1
				}
				if (targetPosEnd > chromEnds[("chr" targetChr)] || (targetPosEnd<0)) {
					position_okay=0
					removeCounter[targetPosEnd_col "-" filterNum+2]=removeCounter[targetPosEnd_col "-" filterNum+2]+1
				}

			}

			if (!(("chr" chr) in chromEnds)) {
				position_okay=0
				## for flag "UNEXPECTED_CHROMOSOME"
				removeCounter[chr_col "-" filterNum+3]=removeCounter[chr_col "-" filterNum+3]+1
			}
			
			if (position_okay==1) {
				if (get_chr_pos==1) {
					chr_pos=(chr ":" pos)
					print $0,chr_pos > out_file_valid
					num_kept+=1
				}
			} else {
				print FNR,"chr:pos",$0 > out_file_invalid
			}
		} else {
			removeCounter[failedBecause]=removeCounter[failedBecause]+1
			num_removed+=1
		}
	}
	}	END { 
		print ("unzip_input.sh\tinput intervals\t" FNR)
		for (i in colFilters) {
		split(i, a, "-")
		print ("unzip_input.sh\trecords removed due to value in column " a[1] " equal to \"" colFilters[i] "\"" "\t" removeCounter[i] )
		}
		print ("unzip_input.sh\trecords passing all filters\t" num_kept)
	}' "$chromInfo_file" -


if [ $# == 1 ]; then
	if test -f "${temp_dir}/.tmp_unzipped_input_.bed"; then mv "${temp_dir}/.unzipped_input_w_chr_pos_.bed" "${temp_dir}/unzipped_input_w_chr_pos.bed"; fi
	if test -f "${temp_dir}/.unzipped_input_w_chr_pos_invalid_pos_.bed"; then mv "${temp_dir}/.unzipped_input_w_chr_pos_invalid_pos_.bed" "${temp_dir}/unzipped_input_w_chr_pos_invalid_pos.bed"; fi
	if test -f "${temp_dir}/.tmp_unzipped_input_.bed"; then mv "${temp_dir}/.tmp_unzipped_input_.bed" "${temp_dir}/tmp_unzipped_input.bed"; fi
	if test -f "${temp_dir}/.tmp_unzipped_input_invalid_pos_.bed"; then mv "${temp_dir}/.tmp_unzipped_input_invalid_pos_.bed" "${temp_dir}/tmp_unzipped_input_invalid_pos.bed"; fi

fi
