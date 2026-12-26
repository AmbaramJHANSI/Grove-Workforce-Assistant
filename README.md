# Grove 2.0 • Workforce assistant

A local portfolio project for answering handbook questions and building a role-based training plan. The four employees, six target roles, twelve courses and twelve policies are fictional. No external account or model is required. Do not enter employee records or expose this demo publicly. Anyone with access can switch profiles.

## 1. Start here

Extract the ZIP into a new folder. Open the workforce directory in VS Code. Keep your original project until you have verified the upgrade.

**Existing installation** — Stop the previous server and back up its plan.sqlite3 file. To preserve the original saved courses, copy that file into this directory before starting Grove for the first time. The first database initialization imports recognized course IDs once into Mira's plan and retains the legacy table. Never overwrite a database that already contains new work. To roll back, run the original application with its original backup.

Use Python 3.12. In Windows PowerShell run

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
~~~

On macOS or Linux run

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
~~~

Visit [Grove](http://127.0.0.1:8000), [interactive API docs](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/api/health). The frontend is already built. For the remaining commands use the same virtual environment, substituting the Windows interpreter path above when necessary.

## 2. Give a three-minute demo

1. Start with Mira Rao and AI Engineer. Ask “Recommend courses and explain the learning budget.” Inspect H04. Mira already knows Python and REST, so the suggested path takes seven hours.
2. Try “How many annual leave days do I have left?” The personal balance is unavailable. Compare with “How much annual leave do I get?” and inspect the source.
3. Choose Dev Shah, AI Engineer and two hours per week. Click Build learning path. REST comes first, followed by retrieval and evaluation. Ten hours take five weeks at that pace.
4. Add the REST course. Mark it complete and confirm. The demo credits the skill immediately. Coverage moves from 1/4 to 2/4. Rebuild the path to see seven hours remaining over four weeks. Saved courses stay in recommendations until completed.
5. Reload and check My plan and Recent activity. Switch to Mira to verify that her plan did not change. Filter Handbook by “loaner” to find the device replacement procedure.

Read [the implementation walkthrough](docs/IMPLEMENTATION.md) for the code path, data model, evaluation, limitations and extension instructions.

## 3. Develop and verify

After editing web files, install Node 22 and run the following from the root. Refresh the browser afterward.

~~~bash
npm ci
npm run build
~~~

To run the backend checks and repeat the offline benchmark

~~~bash
python -m unittest discover -v
python -m evaluation.run
~~~

For the optional browser test

~~~bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m tests.smoke
~~~

The test starts its own temporary database and server. Set CHROME to an installed Chromium executable to use that instead. The GitHub Actions workflow builds React and runs both suites on push and pull request.

## 4. Optional local AI

Start Ollama on the same machine as the Python server. Download the two models, then set the variables before restarting the API. Either variable can be omitted. In PowerShell use

~~~powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
$env:CHAT_MODEL="llama3.2:3b"
$env:EMBED_MODEL="nomic-embed-text"
.\.venv\Scripts\python.exe -m uvicorn main:app
~~~

On macOS or Linux run the same pull commands and then

~~~bash
CHAT_MODEL=llama3.2:3b EMBED_MODEL=nomic-embed-text python -m uvicorn main:app
~~~

Model calls use 127.0.0.1 port 11434. The model badge indicates configuration only. The optional summary appears separately and may be wrong. Check the cited text. If a model fails to respond, direct results remain available. Unset the variables and restart to return to offline mode. The project reads environment variables directly.

## 5. Optional local container

The Dockerfile uses the compiled frontend. Build it again after changes. The following starts the default offline experience with a persistent volume.

~~~bash
docker build -t grove-local .
docker run --rm -p 127.0.0.1:8000:8000 -v grove-data:/state grove-local
~~~

The container has its own loopback address, so a host Ollama instance is not automatically available. The native Python setup is recommended for model experiments.
