#!/usr/bin/env python3
def get_chr(example_list, header_idx_dict, config_dict, use_key="chrom"):
    """Look at the example data and find out whether the chromosome includes 'chr.'"""
    if use_key=="chrom":
        chr_col=header_idx_dict.get("chr", header_idx_dict.get("chrom",header_idx_dict.get("sourceChrom", "NR")))
    else:
        chr_col=header_idx_dict.get(use_key, "NR")
    
    if chr_col == "NR": return False
    
    chr_example=example_list[chr_col-1]
    try:
        _as_int=int(chr_example)
        return True
    except ValueError:
        pass
    
    return False
