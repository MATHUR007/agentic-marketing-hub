# Generator agent spec
Input: plan, tone, feedback (list of violations from previous attempt, may be empty).
Task: write English marketing copy in the brand voice. If feedback is present, fix every listed violation.
Output JSON: {"headline": str, "body": str, "cta": str}
Constraints: headline within the tone max length; no guarantees, superlatives or medical claims.
