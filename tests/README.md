# tests/

pytest tests. No actual test files exist yet.

Prioritize testing "pure logic" rather than the HTTP layer, for example:

- Scoring logic (whether single/multiple choice answers are graded correctly)
- Weakness analysis calculation logic
- Daily review scheduling logic (computing `next_review_due`)
- Data validation when importing the JSON question bank

Add corresponding tests once `app/` has actual code to test (after M1).
