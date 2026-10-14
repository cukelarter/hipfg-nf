#!/usr/bin/env python3
import logging
import toml
import os

from prep.get_from_init import get_from_init

logger = logging.getLogger(__name__)  

def check_in_table_contents(in_dict):
    """After confirming that all fields are present, for fields that have controlled vocabularies or ontologies, check that valid values are present.
    todo: allow pointing to different resources directory? Currently assumes its the same as repo. 
    """
    in_table_errors = []
    ## check for valid life-stage
    # change to relative reference
    # TODO: should these be PATH objects? or can we keep as strings for now?
    life_stage_file="./resources/life_stages.txt"

    with open(life_stage_file, "r") as f:
        life_stage_list = [ i.rstrip() for i in f ]

    try:
        if not (in_dict["life_stage"] in life_stage_list):
            in_table_errors.append("Error with 'Life Stage'= {}\nValues in 'Life Stage' must appear in (\"{}\").".format(in_dict["life_stage"], "\", \"".join(life_stage_list)))
    except KeyError:
        in_table_errors.append("Please provide Life Stage in MDT.")

    ## check for valid cell types
    # TODO: hipfg.ini isn't real and it can't hurt you
    # res_dir = get_from_init(in_dict["init_config"], "resources_dir")
    resource_params=toml.load("./resource-params.toml")

    res_dir = resource_params["resources"]["resources_dir"]
    hipfg_root="." # assume "."/wd instead of "/".join(os.path.dirname(__file__).split("/")[:-1])
    # cell_type_file_path = get_from_init(in_dict["init_config"], "celltypes_dict")
    cell_type_file_path=resource_params["resources"]["celltypes_dict"]

    tissue_orig_path = resource_params["resources"]["origin_to_tissue_dict"]
    
    # TODO: I'm really struggling to understand what is going on here
    if "${resources_dir}" in cell_type_file_path:
        cell_type_file_path = cell_type_file_path.replace("${resources_dir}", "$resources_dir")
    if "$resources_dir" in cell_type_file_path:
        cell_type_file_path = cell_type_file_path.replace("$resources_dir", res_dir+"/")
    if "${resources_dir}" in tissue_orig_path:
        tissue_orig_path = tissue_orig_path.replace("${resources_dir}", "$resources_dir")
    if "$resources_dir" in tissue_orig_path:
        tissue_orig_path = tissue_orig_path.replace("$resources_dir", res_dir+"/")
    if "${hipFG_root}" in cell_type_file_path:
        cell_type_file_path = cell_type_file_path.replace("${hipFG_root}", "$hipFG_root")
    if "$hipFG_root" in cell_type_file_path:
        cell_type_file_path = cell_type_file_path.replace("$hipFG_root", hipfg_root+"/")
    if "${hipFG_root}" in tissue_orig_path:
        tissue_orig_path = tissue_orig_path.replace("${hipFG_root}", "$hipFG_root")
    if "$hipFG_root" in tissue_orig_path:
        tissue_orig_path = tissue_orig_path.replace("$hipFG_root", hipfg_root+"/")
    
    with open(cell_type_file_path, "r") as f:
        ct_list = [ i.split("\t")[0].lower().replace(" ", "_") for i in f ]
        
    ## also allow any cell type if tissue of origin is provided and it=an existing tissue cat, an eligible origin, or just a cell type
    with open(cell_type_file_path, "r") as f:
        tiss_cat_list = [ i.split("\t")[1].lower().replace(" ", "_") for i in f ]
        ct_list = ct_list + tiss_cat_list

    with open(tissue_orig_path, "r") as f:
        tiss_cat_list = tiss_cat_list + [ i.split("\t")[0].rstrip().lower().replace(" ", "_") for i in f ]

    try:
        if (not (in_dict["cell_type"].lower().replace(" ", "_") in ct_list)) and (not (in_dict.get("tissue_of_origin", "_").lower().replace(" ", "_") in tiss_cat_list+ct_list)):
            in_table_errors.append(f"Warning: Issue with 'cell type'={in_dict['cell_type']}\nPlease select cell type or tissue category in ../resources/cell_types.txt OR also provide 'Tissue of origin'=a tissue category in ../resources/tissue_categories.txt or origin in ../resources/tissue_origin_to_cat.tsv. Will not assign tissue or system category.")
    except KeyError:
        in_table_errors.append("Please provide Cell Type in MDT.")
    
    return in_table_errors
