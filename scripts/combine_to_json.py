import json
import csv
import os

def combine_data():
    level_path = 'data/phase1_levels_gemini.tsv'
    freq_path = 'data/de_full.txt'
    output_path = 'data/german_cefr_wordlist.json'

    # 1. Load levels
    levels = {}
    if not os.path.exists(level_path):
        print(f"Error: {level_path} not found")
        return

    with open(level_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        for row in reader:
            if len(row) >= 2:
                word, level = row[0].strip(), row[1].strip()
                levels[word] = level

    # 2. Load frequencies
    # We'll also track the rank based on the order in de_full.txt
    rates = {}
    ranks = {}
    if not os.path.exists(freq_path):
        print(f"Error: {freq_path} not found")
        return

    with open(freq_path, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            parts = line.strip().split() # Handles any number of spaces/tabs
            if len(parts) >= 2:
                # Word is everything before the last part which is the count
                word = " ".join(parts[:-1])
                rate_str = parts[-1]
                try:
                    rate = int(rate_str)
                    rates[word] = rate
                    if word not in ranks: # Keep the highest rank (first appearance)
                        ranks[word] = i
                except ValueError:
                    continue

    # 3. Combine
    combined = []
    missing_freq = 0
    
    # We iterate over the level list as it is the "work" to be combined
    for word, level in levels.items():
        rate = rates.get(word)
        rank = ranks.get(word)
        
        if rate is None:
            # Try lowercase if not found? 
            # But the level list should match the frequency list.
            rate = 0
            missing_freq += 1
            rank = 999999 # Very high rank for missing words

        combined.append({
            "word": word,
            "rate": rate,
            "level": level,
            "rank": rank
        })

    # 4. Sort by rank (original frequency order)
    combined.sort(key=lambda x: x['rank'])

    # 5. Save to JSON
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    print(f"Successfully combined {len(combined)} words.")
    print(f"Output saved to: {output_path}")
    if missing_freq > 0:
        print(f"Warning: {missing_freq} words from level list were not found in frequency list.")

if __name__ == "__main__":
    combine_data()
