# PolyLingo ML Evaluation + MySQL Upgrade

## 1) Install Python packages

Open a terminal in the project folder and activate your existing virtual environment, then run:

```bash
pip install -r requirements.txt
```

## 2) Run the real TF-IDF + Logistic Regression evaluation

```bash
python train_evaluate.py
```

This trains two independent classifiers using the CSV files' existing `train` and `test` labels. It prints accuracy, weighted precision, recall, F1 and confusion matrices. It saves:

- `artifacts/intent_classifier.joblib`
- `artifacts/language_classifier.joblib`
- `artifacts/evaluation_results.json`

Expected results with the supplied CSV version:

- Intent: 480 train / 120 test; 96.67% accuracy (116/120)
- Language: 100 train / 25 test; 100.00% accuracy (25/25)

These are reproducibility reference results for the bundled synthetic/curated teaching data. The 25-example language test is too small to support a broad real-world accuracy claim.

## 3) Set up MySQL

1. Start MySQL using XAMPP, MySQL Workbench, or your local MySQL service.
2. Open phpMyAdmin (`http://localhost/phpmyadmin`) or MySQL Workbench.
3. Import/run `schema.sql`.
4. Copy `.env.example` to `.env` (keep your existing Groq key in `.env`; do not overwrite it with the placeholder).
5. Set the MySQL variables in `.env`:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=polylingo
MYSQL_USER=root
MYSQL_PASSWORD=
```

Use your actual MySQL username/password. If your MySQL root account has a password, put it in `MYSQL_PASSWORD`.

## 4) Start the app

```bash
python app.py
```

Open `http://127.0.0.1:5000`.

Check MySQL connection:

`http://127.0.0.1:5000/api/db/status`

A successful result includes `"connected": 1`.

## 5) Test ML endpoints

Run evaluation from Flask:

```http
POST http://127.0.0.1:5000/api/evaluation/run
```

Test intent prediction:

```http
POST http://127.0.0.1:5000/api/ml/predict
Content-Type: application/json

{"task":"intent","text":"Help me prepare for my exam"}
```

Test language prediction:

```http
POST http://127.0.0.1:5000/api/ml/predict
Content-Type: application/json

{"task":"language","text":"నాకు రేపు పరీక్ష ఉంది"}
```

The `confidence` returned for one prediction is not the same thing as test-set accuracy.

## 6) What MySQL stores

- `conversations`: one record per browser conversation ID
- `messages`: user and assistant messages from completed exchanges
- `evaluation_runs`: metric summaries each time evaluation is run (if MySQL is available)

Chat remains available if MySQL is offline; persistence is simply skipped and logged. The uploaded source's chat UI does not have user login, so these records are conversation IDs, not authenticated user accounts.

## Notes

- This addition does not train GPT-OSS-20B or Whisper. It trains separate small TF-IDF + Logistic Regression classifiers.
- The current chatbot's Groq request does not automatically consume the CSV datasets or use the intent classifier to route messages.
- The MySQL integration requires a running MySQL server and valid credentials; this package cannot verify your local MySQL installation remotely.
- Never share `.env` or expose API keys in screenshots or GitHub.
