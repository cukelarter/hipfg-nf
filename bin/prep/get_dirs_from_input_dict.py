#!/usr/bin/env python3
# Notes 9/22/26:
# This only produces differential outputs when different temp dir and output dirs are perscribed
# TODO: kill this

def get_dirs_from_input_dict(input_table, sample_line_num):
    """Before even establishing a whole input dictionary, determine where the work space will be"""
    _all_fileids, _all_initconfigs = [], []
    with open(input_table, "r") as f:
        line = f.readline()
        line_counter = 1
        while line:
            if line_counter==1:
                input_header=line.rstrip().split("\t")
                
            if line_counter == sample_line_num:
                input_line = line.replace("\n","").split("\t")  

            line = f.readline()
            line_counter += 1  

    input_dict = { val.lower().replace(" ","_"):input_line[i] for i, val in enumerate(input_header) }
    input_dict = { i:input_dict[i] for i in ("fileid", "temp_directory", "output_directory") }
    return input_dict
