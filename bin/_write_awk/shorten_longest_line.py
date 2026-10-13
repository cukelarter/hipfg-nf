#!/usr/bin/env python3
import re


def shorten_longest_line(out_str):
    """Read in a string and create a new version of it with any line longer than 170 characters split across multiple lines"""
    spl_str = out_str.split("\n")
    
    new_str = "\n".join(spl_str[:3])
    for i in spl_str[3:]:
        if len(i) < 170:
            new_str += i + "\n"

        else:
            last_split = i
            while len(last_split) > 170:
                try:
                    first_end = re.search("; ", last_split).span()[1]
                except AttributeError:
                    break

                test_split = ""
                read_split = last_split
                while len(test_split) < 170: 
                    try:
                        first_end = re.search("; ", read_split).span()[1]
                        test_split += read_split[:first_end]
                        read_split = read_split[(first_end):]
                    except AttributeError:
                        break
                
                new_str += test_split + "\n"
                last_split = last_split[len(test_split):]
                
            new_str += last_split + "\n"
            
    return new_str
   