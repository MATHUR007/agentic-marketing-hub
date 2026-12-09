# Brand-guideline judge spec
Input: brand tone and labelled texts (draft plus localised outputs).
Task: be strict. Flag any text that uses slang, puns, idioms, forced humour, hype or pressure words, jargon,
or exaggerated claims. Do not give the benefit of the doubt: plain, warm, direct copy is the standard.
Output JSON: {"violations": [{"where": label, "rule": "Brand voice", "detail": "quote the exact offending words and say why"}]}
Return {"violations": []} only if every text is plain and direct.
