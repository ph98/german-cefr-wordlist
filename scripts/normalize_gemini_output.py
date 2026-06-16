#!/usr/bin/env python3
import sys

input_file = "data/phase1_input.tsv"
output_file = "data/phase1_levels_gemini.tsv"
normalized_file = "data/phase1_levels_gemini_normalized.tsv"

try:
    with open(input_file, 'r', encoding='utf-8') as f_in, \
         open(output_file, 'r', encoding='utf-8') as f_out, \
         open(normalized_file, 'w', encoding='utf-8') as f_norm:
        
        for line_num, (in_line, out_line) in enumerate(zip(f_in, f_out), 1):
            in_parts = in_line.strip().split('\t')
            out_parts = out_line.strip().split('\t')
            
            if len(in_parts) < 2:
                print(f"Error at input line {line_num}: {in_line.strip()}")
                sys.exit(1)
                
            lemma = in_parts[1]
            level = out_parts[-1]
            
            if level not in ["A1", "A2", "B1", "B2", "C1", "C2", "X"]:
                print(f"Warning at line {line_num}: Unexpected level '{level}'")
                
            f_norm.write(f"{lemma}\t{level}\n")

    print(f"Successfully normalized to {normalized_file}")

except Exception as e:
    print(f"An error occurred: {e}")
    sys.exit(1)
