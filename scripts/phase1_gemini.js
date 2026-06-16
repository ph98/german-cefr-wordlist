const fs = require('fs');
require('dotenv').config();
const { GoogleGenerativeAI } = require('@google/generative-ai');

const INPUT_FILE = 'data/phase1_input.tsv';
const OUTPUT_FILE = 'data/phase1_levels_gemini.tsv';
const BATCH_SIZE = 500;
const DELAY_BETWEEN_BATCHES = 4000;

const SYSTEM_PROMPT = "You are an expert in German as a foreign language (DaF) and in CEFR vocabulary leveling. You assign each German lemma a single CEFR level: A1, A2, B1, B2, C1, or C2.\n\nCEFR vocabulary guide:\n- A1: basic survival words — concrete everyday objects, core function words (articles, pronouns, common prepositions/conjunctions), numbers, greetings, family, food, immediate needs.\n- A2: everyday routines, simple shopping/travel/directions, frequent verbs and common adjectives, basic time expressions.\n- B1: opinions, experiences, plans, work/study topics, common connectors, and abstract concepts that are nonetheless frequent in daily life.\n- B2: more abstract and argumentative vocabulary, nuance, register awareness, standard but lower-frequency words, common specialized everyday domains.\n- C1: sophisticated, abstract, idiomatic, formal/academic vocabulary; precise, lower-frequency words.\n- C2: rare, highly specialized, literary, archaic, or very precise/nuanced terms.\n\nRules:\n1. Use 'prior' as your anchor. Keep it unless the word's concreteness/abstractness, register, or typical teaching placement clearly justifies a change.\n2. You may move AT MOST ONE band from the prior (e.g. prior B1 -> only A2/B1/B2).\n3. Judge the most common everyday sense of the word.\n4. If a line is clearly NOT a normal German learning word (proper noun, foreign word, fragment, abbreviation), output level 'X' so it can be removed.\n\nOutput format — STRICT:\n- One line per input line, in the SAME ORDER.\n- Each line exactly: lemma <TAB> level\n- No header, no numbering, no commentary, no markdown, no blank lines.";

async function run() {
    const apiKey = process.env.GEMINI_API_KEY;
    if (!apiKey) {
        console.error("ERROR: GEMINI_API_KEY environment variable not set in .env");
        process.exit(1);
    }

    const genAI = new GoogleGenerativeAI(apiKey);
    
    // Using Gemini 3.5 Flash as verified from your available models
    const model = genAI.getGenerativeModel({ 
        model: "gemini-3.5-flash",
        systemInstruction: SYSTEM_PROMPT
    });

    console.log("Reading " + INPUT_FILE + "...");
    if (!fs.existsSync(INPUT_FILE)) {
        console.error("ERROR: " + INPUT_FILE + " not found.");
        process.exit(1);
    }
    const inputContent = fs.readFileSync(INPUT_FILE, 'utf-8');
    const lines = inputContent.trim().split('\n');
    console.log("Loaded " + lines.length + " lemmas.");

    const batches = [];
    for (let i = 0; i < lines.length; i += BATCH_SIZE) {
        batches.push(lines.slice(i, i + BATCH_SIZE));
    }

    const writeStream = fs.createWriteStream(OUTPUT_FILE);
    console.log("Processing " + batches.length + " batches...");

    for (let i = 0; i < batches.length; i++) {
        const batch = batches[i];
        console.log("  [Batch " + (i + 1) + "/" + batches.length + "] Sending " + batch.length + " lemmas...");

        const prompt = "Here is the batch:\n" + batch.join('\n');

        try {
            const result = await model.generateContent(prompt);
            const response = await result.response;
            const text = response.text().trim();

            writeStream.write(text + '\n');
            console.log("  ✓ Batch " + (i + 1) + " written.");

            if (i < batches.length - 1) {
                await new Promise(resolve => setTimeout(resolve, DELAY_BETWEEN_BATCHES));
            }
        } catch (error) {
            console.error("  ✗ Error in Batch " + (i + 1) + ": " + error.message);
        }
    }

    writeStream.end();
    console.log("\nDONE. Results saved to " + OUTPUT_FILE);
}

run().catch(err => {
    console.error('Unexpected error:', err);
    process.exit(1);
});
