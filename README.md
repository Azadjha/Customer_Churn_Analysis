# Telecom Churn Predictor

An end-to-end machine-learning web application for estimating telecom customer churn risk. The project includes a Streamlit web interface, a scikit-learn prediction pipeline, Plotly charts, CSV data, and a SQLite database for saved individual predictions.

The interface and application logic are both written in Python. Streamlit renders the web UI in the browser; this project does not use a separate JavaScript frontend or REST API. Home is the landing page with one route into Predict Churn. The other pages are reached through the custom navigation menu shown on the prediction page and other app pages.

## Contents

- [Project features](#project-features)
- [Technology](#technology)
- [Quick start](#quick-start)
- [Application pages](#application-pages)
- [Application architecture and data flow](#application-architecture-and-data-flow)
- [Dataset](#dataset)
- [Model training and prediction](#model-training-and-prediction)
- [Database structure](#database-structure)
- [SQL analysis file](#sql-analysis-file)
- [Project structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)

## Project features

- Predict churn probability for one customer from an interactive form.
- Automatically save each successful single-customer prediction to SQLite.
- Filter, review, export, and delete saved prediction-history records.
- Upload a CSV and score multiple customers; download the results as a CSV.
- Explore churn patterns in the source dataset with interactive charts and filters.
- Inspect model evaluation metrics, ROC curve, confusion matrix, and feature importance.
- Adjust a customer profile and compare hypothetical churn probabilities.
- Download a sample CSV template for batch predictions.

## Technology

| Component | Technology | Role |
|---|---|---|
| Web application and UI | Python, Streamlit | Forms, page navigation, interactions, and rendering |
| Data handling | pandas, NumPy | Read, transform, and display tabular/numeric data |
| Machine learning | scikit-learn | Preprocessing, model training, and churn scoring |
| Charts | Plotly | Interactive charts and prediction gauges |
| Prediction history | SQLite via Python `sqlite3` | Store and retrieve saved individual predictions |

The required Python packages are listed in [requirements.txt](requirements.txt).

## Quick start

Run the following commands from the project directory (the directory containing `requirements.txt`).

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Train the model (only if model files are missing or need to be regenerated)

```bash
python train_model.py
```

Training reads `data/raw/telco_churn.csv`, writes cleaned data to `data/processed/churn_clean.csv`, and produces `model/churn_model.pkl` and `model/metrics.json`.

### Start the web app

```bash
streamlit run app/Home.py
```

Open the URL printed by Streamlit (normally `http://localhost:8501`). Stop the server with `Ctrl+C` in the terminal.

## Application pages

| Page | What it does |
|---|---|
| **Home** | Landing page showing a prominent Predict Churn button, dataset KPIs, model information, saved-prediction counts, and descriptions of every page. |
| **1 - Predict Churn** | Collects one customer's profile, estimates probability and risk, shows heuristic risk factors, and automatically saves the successful prediction. |
| **2 - Batch Prediction** | Accepts a CSV with the required model inputs, displays per-row scores and risk levels, and offers a results download. Batch results are not currently written to the database. |
| **3 - Analytics Dashboard** | Filters the cleaned source dataset and plots churn by contract, tenure, internet service, and payment method, plus monthly-charge comparisons. |
| **4 - Model Insights** | Displays cross-validation comparison, test metrics, ROC curve, confusion matrix, and feature importances. |
| **5 - Prediction History** | Lists saved individual predictions with display row numbers starting at 0; distinguishes total saved records from rows matching current filters; supports CSV export and deleting a selected row. |
| **6 - What-If Simulator** | Adjusts a profile and compares its current probability with hypothetical changes such as a longer contract or added support. Scenarios are not saved to history. |
| **7 - About** | Describes the dataset, cleaning, model, limitations, and possible future improvements. |

### Batch CSV format

The uploaded CSV must contain the 19 model input columns listed in the [Dataset](#dataset) section. An optional `customerID` column is displayed when provided. The page includes a downloadable sample template.

## Application architecture and data flow

```text
Browser
  -> Streamlit page (Python UI)
  -> Python page logic
      -> scikit-learn model for probability
      -> database.py for SQLite history operations
  -> Streamlit renders results in the browser
```

For an individual prediction:

1. The user submits the customer profile on **Predict Churn**.
2. The page builds a pandas DataFrame using the model's 19 input features.
3. The trained scikit-learn pipeline returns the churn probability.
4. The app maps the probability to a risk label and displays the result.
5. `save_prediction()` inserts the customer ID, result, selected profile fields, notes, and timestamp into `prediction_history` in `data/churn.db`.
6. **Prediction History** calls `get_history()` to read the database and render the records.

`init_db()` creates the database directory and tables if they do not already exist. The Home, Predict Churn, and Prediction History pages initialize the database before using it.

The default Streamlit sidebar navigation is disabled. A shared custom navigation menu is shown on Predict Churn and the other app pages; Home provides only the Predict Churn link.

## Dataset

The project uses the IBM Telco Customer Churn dataset, available from [Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn).

- Source CSV: `data/raw/telco_churn.csv`
- Dataset size: 7,043 rows and 21 columns in the supplied CSV.
- Columns: customer identifier (`customerID`), 19 model input features, and target (`Churn`).
- Target values: `Yes` and `No`.
- Approximate churn rate: 26.5%.
- The customer identifier is not used as a model feature.

Input features are:

- **Numeric:** `SeniorCitizen`, `tenure`, `MonthlyCharges`, `TotalCharges`.
- **Categorical:** `gender`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`.

During training, `TotalCharges` is converted to numeric; invalid/blank values are treated as missing and filled with the column median. The cleaned dataset is saved as `data/processed/churn_clean.csv`.

## Model training and prediction

Run `python train_model.py` to train and evaluate the candidate models.

1. The training script reads and cleans the source CSV.
2. It creates a stratified 80/20 train/test split using a fixed random seed.
3. Numeric columns are standardized with `StandardScaler`.
4. Categorical columns are one-hot encoded with unknown categories ignored.
5. The script compares Logistic Regression, Random Forest, and Gradient Boosting using stratified 5-fold cross-validation with ROC-AUC scoring.
6. It selects the candidate with the highest mean cross-validation ROC-AUC, fits it on the training split, and evaluates it on the held-out test split.
7. It saves the fitted preprocessing/model pipeline and evaluation metrics.

### Model artifacts

- `model/churn_model.pkl` - serialized scikit-learn preprocessing and classifier pipeline.
- `model/metrics.json` - selected model name, cross-validation scores, test metrics, ROC curve values, confusion matrix, feature names/importances, and train/test sizes.

The model's evaluation metrics are viewable on the **Model Insights** page. Training metrics are not a guarantee of future performance.

### Risk labels

The app maps estimated probability to labels as follows:

| Probability | Risk label |
|---|---|
| Below 0.30 | Low |
| 0.30 to below 0.60 | Medium |
| 0.60 or higher | High |

The probability is a model estimate, not certainty that a customer will or will not churn. The top factors on the single-prediction page are rule-based indicators, not SHAP explanations.

## Database structure

The local SQLite database is `data/churn.db`. It is opened and managed by `app/utils/database.py`; SQLite does not require a separate database server.

### `prediction_history`

This is the main table for individual predictions. Each successful submission on **Predict Churn** creates one row.

| Column | SQLite type | Purpose |
|---|---|---|
| `id` | INTEGER | Auto-incrementing primary key |
| `customer_id` | TEXT | Customer identifier entered in the form |
| `predicted_at` | TEXT | Prediction timestamp |
| `churn_probability` | REAL | Estimated churn probability, stored rounded to four decimal places |
| `risk_level` | TEXT | Low, Medium, or High |
| `tenure` | REAL | Customer tenure in months |
| `monthly_charges` | REAL | Monthly charges |
| `contract` | TEXT | Contract selection |
| `internet_service` | TEXT | Internet service selection |
| `tech_support` | TEXT | Tech support selection |
| `notes` | TEXT | Optional note from the form |

### `batch_runs`

This table is created by `init_db()` and has columns `id`, `run_at`, `filename`, `total_rows`, and `churn_count`. The current Batch Prediction page does not write to this table; it shows the results and provides a CSV download instead.

SQLite may also show an internal `sqlite_sequence` table for tracking auto-increment IDs. It is managed by SQLite.

The prediction-history page supports risk filtering, 7/30/90-day or all-time filtering, CSV download, and deleting a selected display row. Display row numbers start at 0 and are renumbered after filtering or deletion; the underlying SQLite primary keys remain unchanged. Its KPIs distinguish the total database count from the number of rows shown by the active filters. The Home page uses the database to show the saved-prediction count and number of high-risk records.

## SQL analysis file

`sql/churn_analysis.sql` contains read-only example queries for churn analysis, including overall churn, churn by contract, internet service, tenure, payment method, and senior-citizen status.

- Queries 1-7 select from a table named `telco`, representing the source customer dataset.
- Query 8 summarizes the app's `prediction_history` table.
- The current `data/churn.db` contains `prediction_history` and `batch_runs`; it does not contain `telco`. To run queries 1-7 against SQLite, first import `data/raw/telco_churn.csv` into the database as a table named `telco` (for example, using DB Browser for SQLite's CSV import).
- The SQL file is not executed automatically by the Streamlit app.

## Project structure

```text
telecom-churn/
├── .streamlit/
│   └── config.toml                 # Theme and Streamlit server settings
├── app/
│   ├── Home.py                     # Landing page and KPI summary
│   ├── pages/
│   │   ├── 1_Predict_Churn.py      # Single-customer prediction and auto-save
│   │   ├── 2_Batch_Prediction.py   # CSV scoring and result download
│   │   ├── 3_Analytics_Dashboard.py # Exploratory churn charts
│   │   ├── 4_Model_Insights.py     # Evaluation metrics and plots
│   │   ├── 5_Prediction_History.py # SQLite history browser
│   │   ├── 6_What_If_Simulator.py  # Scenario comparison
│   │   └── 7_About.py              # Dataset and model documentation
│   └── utils/
│       ├── charts.py               # Shared Plotly chart helpers
│       ├── database.py             # SQLite initialization and CRUD helpers
│       ├── model_loader.py         # Model/metrics loading and risk labels
│       └── navigation.py           # Shared custom page navigation
├── data/
│   ├── raw/telco_churn.csv         # Source dataset
│   ├── processed/churn_clean.csv   # Cleaned dataset generated by training
│   └── churn.db                    # SQLite prediction-history database
├── model/
│   ├── churn_model.pkl             # Trained pipeline
│   └── metrics.json                # Training and evaluation metrics
├── notebooks/                      # Notebook workspace
├── reports/                        # Report workspace
├── sql/
│   └── churn_analysis.sql          # Example churn analysis queries
├── train_model.py                  # Data cleaning, training, and evaluation
├── requirements.txt                # Python dependencies
└── README.md
```

## Troubleshooting

- **"Model not found"**: run `python train_model.py` from the project directory and verify `model/churn_model.pkl` exists.
- **Dataset file not found**: verify `data/raw/telco_churn.csv` exists before training or opening dataset-based analytics pages.
- **No history records**: submit a new prediction on **Predict Churn**. Individual predictions are saved automatically; batch predictions are not added to history.
- **SQL error: no such table `telco`**: import the source CSV into SQLite as a table named `telco` before running queries 1-7 in `sql/churn_analysis.sql`.
- **Port 8501 is already in use**: stop the other Streamlit process or start this app on another port, for example `streamlit run app/Home.py --server.port 8502`.

## Limitations

- The dataset is an anonymized benchmark and may not represent every real telecom business.
- The model uses a static customer snapshot, not time-series behavior.
- The model is trained once and may need retraining as customer behavior changes.
- The data has class imbalance; the current training script does not use class weights or resampling.
- The single-prediction page's explanatory factors are hand-written rules, not model attribution.
- The What-If page compares model outputs; it does not prove that the suggested action will cause the probability to change in reality.

