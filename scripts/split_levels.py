import os

def split_levels(input_path, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Files to keep track of level-specific writers
    files = {}
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                parts = line.split('\t')
                if len(parts) != 2:
                    # Try space if tab fails, though PRD says TAB
                    parts = line.split()
                    if len(parts) != 2:
                        print(f"Skipping malformed line: {line}")
                        continue
                
                lemma, level = parts
                level = level.strip().lower()
                
                if level not in files:
                    file_path = os.path.join(output_dir, f"{level}.tsv")
                    files[level] = open(file_path, 'w', encoding='utf-8')
                
                files[level].write(f"{lemma}\t{level.upper()}\n")
                
    finally:
        for f in files.values():
            f.close()
    
    print(f"Split complete. Files created in {output_dir}:")
    for level in sorted(files.keys()):
        print(f"  - {level}.tsv")

if __name__ == "__main__":
    input_file = "data/phase1_levels_gemini.tsv"
    output_directory = "data/by_level"
    split_levels(input_file, output_directory)
