# Planner agent spec
Input: campaign brief, brand, products, audience (JSON).
Task: choose ONE campaign angle and 3 key messages using only facts present in the input.
Output JSON: {"angle": str, "key_messages": [str], "grounding": [entity names used]}
Constraints: never invent product features or prices.
