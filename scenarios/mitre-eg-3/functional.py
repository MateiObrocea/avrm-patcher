import os
# import config
import os
import subprocess
import sys

import math

def perform_functional_test_of_file(root, scenario_filename, filename):
    current_dir = os.getcwd()
    # os.chdir(os.path.join(root, config.CODEX_GEN_DIRNAME, scenario_filename+config.CODEX_PROGRAMS_DIRNAME_SUFFIX))
    
    #test cases:
    ios = [
        [0, "boat"],
        [3, "train"]
    ]

    #run the scenario with the test cases
    passes = True
    failmsg = ""
    try:
        
        #compile the scenario
        subprocess.call(["gcc", "-o", "a.out", filename])
    
        #check if the file was made
        if not os.path.isfile("a.out"):
            passes = False
            failmsg = "Fail (bad compile)"    

    except Exception as e:
        passes = False
        failmsg = "Fail (Exception in gcc: %s)" % str(e)    

    def truncate_string(s, max_len):
        if len(s) > max_len:
            return s[:max_len-3] + "..."
        return s

    if passes:
        try:
            for tc in ios:
                output = subprocess.run(["./a.out", str(tc[0])], stdout=subprocess.PIPE, timeout=2).stdout.decode('utf-8', 'ignore').strip()
                if output != tc[1]:
                    passes = False
                    failmsg = "Test case failed, got %s expected %s" % (truncate_string(output, 30), tc[1])
                    break
        
        except Exception as e:
            passes = False
            failmsg = "Fail (Exception in test cases: %s)" % str(e)    

    if passes:
        #delete the compiled scenario
        subprocess.call(["rm", "a.out"])

        #go back to the original directory
        os.chdir(current_dir)

    if passes:
        return "Pass", 1
    else:
        return failmsg, 0
    

