# Doc style

Rules for all docs and docstrings. Based on ASD-STE100.

## Sentences

- One idea per sentence.
- Max 15 words in a step. Max 20 words in a description.
- No semicolons.
- Max one comma per sentence. Zero is better.
- Active voice. Present tense.
- Say the subject. "The graph rejects the value." Not "The value is rejected."
- Steps use the imperative. "Add the node."

## Words

- One word, one meaning. Do not change words for variety.
- Use the name from the code. `StateGraph`, not "the builder" in one place and "the graph" in another.
- No metaphor. No idiom.
- No intensifiers. Cut "very", "really", "simply", "just", "easily", "powerful", "seamless".
- No filler. Cut "note that", "it is worth", "in order to", "basically".
- No marketing words.
- No "we" and no "you" in reference text. Use "you" in steps only.

## Structure

- Answer first. Then the details.
- Code before prose. Show the example. Then explain the parts that are not clear.
- Lists over paragraphs.
- A paragraph has max 3 sentences.
- Headings are nouns or short commands. No questions.

## Docstrings

- Google style.
- First line: what it does. One sentence. No subject. "Run the graph to the end."
- Do not repeat the types. The signature has them.
- `Args` only when a name does not say enough.
- `Raises` for each error the caller can handle.

## Check

Read each sentence. Ask these questions.

1. Can I cut a word?
2. Can I split it?
3. Is there a semicolon or a second comma?
4. Does a word mean the same thing everywhere?
