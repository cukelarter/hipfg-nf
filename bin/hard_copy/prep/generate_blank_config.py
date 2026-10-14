#!/usr/bin/env python3
def generate_blank_config(desired_type, bed_req_desc, bed_opt_desc):
    """
    For a given data-type, create a config file to be filled out by the user. 
    """
    with open(f"config_{desired_type}.txt", "w") as f:
        f.write("## REQUIRED FIELDS\n")
        f.write("\n".join([ f"{i}=" for i in bed_req_desc]))
        f.write("## OPTIONAL FIELDS\n")
        f.write("\n".join([ f"{i}=" for i in bed_opt_desc]))
