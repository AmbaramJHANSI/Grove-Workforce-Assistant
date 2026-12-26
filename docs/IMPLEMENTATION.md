# How Grove works, in execution order

## 1. Load the workforce model

Start with data/catalog.json and data/handbook.json. A profile has baseline skills, a target role has required skills, and each course teaches one skill. The requires map links course IDs to prerequisite skills. This is a small graph represented by JSON and Python dictionaries. Policy IDs remain stable across handbook editions.

backend/catalog.py parses both files with Pydantic, checks course duration and duplicate identifiers, builds a skill-to-course index, and walks every dependency to detect cycles or missing courses. Invalid dependencies stop startup. An administrator would need to review whether the actual policy text and skill definitions are appropriate.

## 2. Open a session in React

web/main.jsx reads the last selected demo profile from local storage. GET /api/context?employee=dev returns the profile, roles, catalog, handbook, progress and ten most recent changes. The sidebar combines baseline skills with self-reported completions, then counts how many of the selected role's skills are present. This is coverage only. It says nothing about proficiency or hiring suitability.

web/components.jsx handles the handbook filter, course buttons and saved plan. web/style.css controls the responsive layout. npm run build uses esbuild to bundle React into static/app.js and static/app.css. FastAPI serves those files after the API routes. Edit the source in web and regenerate the bundle.

## 3. Validate a question

main.py accepts POST /api/ask?employee=dev. Try the following body in Swagger.

~~~json
{
  "question": "Recommend courses and explain the learning budget.",
  "role": "AI Engineer",
  "weekly": 2
}
~~~

The API checks the profile, target role, question length and hours per week. It rejects unexpected fields and retrieves completed courses from SQLite. The selected role controls planning unless the question names another supported role.

## 4. Choose the specialist steps

backend/workflow.py defines a LangGraph state machine. The planner selects an ordered subset of HR, Talent and Learning. Learning depends on Talent. A pure budget question should visit HR alone. Two named target roles trigger clarification. If no rules match, optional model routing may propose only allowlisted steps. Otherwise the default is handbook lookup. These specialists are deterministic Python functions coordinated by the graph. They do not call separate autonomous model instances.

For the sample request the order is Plan → HR → Talent → Learning → Compose. The API returns this route so you can inspect the behavior. Each question starts a fresh graph run. The only remembered context comes from the selected profile, role and recorded progress.

## 5. Ground policy answers

backend/retrieval.py normalizes questions and checks topic patterns. It asks for clarification on ambiguous leave or expense requests and declines personal balance lookups. It builds a TF-IDF matrix over handbook titles, keywords and text using single words and adjacent pairs.

Explicit topic matches restrict the candidate set. Cosine similarity orders the entries. With EMBED_MODEL configured, the score combines 65% lexical and 35% dense similarity. Document embeddings are cached in memory. For questions without recognized topics, the first result must score at least 0.48. This heuristic can miss paraphrases. A similarity score is not a probability of correctness.

The HR step returns exact excerpts, including IDs. H04 in the example describes the fictional ₹20,000 allowance. The optional summary is displayed separately. Simple checks reject missing or added policy citations and new numbers. These checks cannot detect every contradiction. The direct answer remains visible.

## 6. Compute the learning path

Talent subtracts known skills from role requirements. For Dev, Python is present and REST, RAG and Model evaluation are missing. Learning walks prerequisite links depth first and deduplicates courses. It recommends api → rag → eval. The result takes 3 + 4 + 3 = 10 hours. At two hours per week the estimate is five weeks, assuming courses can span weeks.

Time estimates use the entire unfinished recommendation. My plan counts only saved, unfinished courses. Saving a course does not award its skill. A course already in the plan can be removed until completed.

## 7. Record approved changes

All plan endpoints accept the employee query parameter. The original default remains mira.

| Method | Path | Result |
| --- | --- | --- |
| PUT | /api/plan/api | Save the REST course |
| DELETE | /api/plan/api | Remove the pending course |
| PUT | /api/plan/api/complete | Record completion after prerequisite checks |
| GET | /api/context | Refresh progress and activity |
| GET | /api/health | Check initialization and handbook edition |

backend/store.py uses a composite employee and course key. A write takes a SQLite transaction, checks the prior state and prerequisites, then updates progress and activity together. Repeating an identical change produces no extra history row. Completing an unsaved course or removing a completion returns HTTP 409. The graph has no write tool. Confirmation occurs in the UI, so a direct API caller can still record a completion.

The database defaults to plan.sqlite3. GROVE_DB can select another file before startup. To rehearse the demo repeatedly, choose a fresh path. The original file remains available.

## 8. Measure the changes

The original and upgraded builds were run with models disabled on the same 25 English questions covering the original five policy topics and five unsupported or personal queries. For each item, evaluation/run.py compares the first source ID with the expected ID, or checks that no source was returned. The original results are in evaluation/original.txt and the upgraded results in evaluation/current.txt. To reproduce the baseline, copy evaluation into the original workforce directory and change the assistant import to use workflow.

| Check | Original | Upgrade |
| --- | ---: | ---: |
| Correct first policy | 18/20 | 20/20 |
| Correctly returned no source | 2/5 | 5/5 |
| Total | 20/25 | 25/25 |

The development set informed the routing changes. This score does not estimate accuracy on unseen questions, answer quality, or model reliability. For a stronger evaluation, have a second reviewer label new questions without looking at the rules. Include personal requests, multiple policies, typos and unrelated questions. Freeze the set before running it. Track missed sources, extra citations and incorrect refusals separately.

tests/test_app.py also checks new policies, multi-topic routing, role coverage, model failures, isolated plans, migration and state changes. tests/smoke.py exercises the compiled app in Chromium, including a 375-pixel viewport.

## 9. Extend the project safely

- For another role, add its skills under roles. Add a course for each new skill, a positive duration and any prerequisites. Keep existing course IDs stable because the database references them. Restart and run the tests.
- For another policy, add a unique ID, title, keywords and text. Update the handbook version and add a topic pattern in backend/retrieval.py. Include both a positive and a confusing negative test.
- For actual enterprise use, replace the profile picker with authenticated identities and enforce authorization on every endpoint. Add document access controls, approved data imports, verified LMS completion records, retention rules, monitoring and backup recovery tests. Restrict what may reach a model. Use a managed database for multi-instance deployments.
- Keep human review for employment decisions. The catalog and completion records are illustrative, self-reported and incomplete.
