# LLM Green AI — Interactive Dashboard 

An interactive Streamlit dashboard to explore LLM evaluation results, focusing on **answer quality** vs **energy/CO₂/latency** and a customizable **best trade‑off** score by model size. All charts are interactive (hover, zoom, pan, legend toggle).

![alt text](image.png)
![alt text](image-1.png)
## 🗂 Dataset schema (required columns)

The app expects the following column names in your Excel file (first sheet is used):
- `Prompt` — integer ID of the question (1..30)
- `Model` — model name (string)
- `Model size` — one of `small`, `medium`, `large`
- `Answer quality` — quality score from 0 to 5 (numeric)
- `Latency (ms)` — latency in milliseconds (numeric)
- `CO2 (g)` — grams of CO₂ (numeric)
- `Energy (Wh)` — watt‑hours consumed (numeric)

> If your file uses slightly different labels (e.g. `Latency`), the app tries a best‑effort rename, but it’s recommended to match the exact names above.

The original dataset was built by testing model with Compar'AI. You can test by your own via this link : https://comparia.beta.gouv.fr

## 📦 Installation

```bash
# (Optional) create a virtual environment
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## ▶️ Run

From the project folder:

```bash
streamlit run app.py
```

By default, the app will try to load the file at:
```
/mnt/data/TP1 Green AI.xlsx
```
Otherwise, use the **sidebar** to upload your own `.xlsx` file.

## 🧭 Dashboard layout

**2×2 grid** as requested:
- **Top‑left:** *Quality vs CO₂ (g)* — scatter with OLS trendline
- **Top‑right:** *Quality vs Energy (Wh)* — scatter with OLS trendline
- **Bottom‑right:** *Latency comparison* — box plot per model (points shown)
- **Bottom‑left:** *Final “best trade‑off” by model size* — bar chart of the best model within each size bucket

### Filters (sidebar)
- `Model`, `Model size` (small/medium/large), and `Prompt` (IDs)

### Trade‑off score
A composite score ranks configurations; **higher is better**:
```
score = norm(Answer quality) / ( α·norm(Energy) + β·norm(CO2) + γ·norm(Latency) )
```
Tune weights **α**, **β**, **γ** in the sidebar to match your priorities.

## 🧩 Customization

- **Styling:** edit `assets/styles.css`
- **Trade‑off logic:** see the `_norm` helper and `tradeoff_score` computation inside `app.py`
- **Trendlines:** charts use `trendline='ols'` (requires `statsmodels`)

## 🗃 Project structure

```
streamlit_llm_dashboard/
├─ app.py
├─ requirements.txt
├─ README.md
├─ assets/
│  └─ styles.css
└─ templates/
   └─ report_template.html
```

## 🛠 Troubleshooting

- **Missing required columns**: ensure the exact names listed in the schema above.
- **Blank plots**: check filters (sidebar). Remove filters to see the full dataset.
- **Trendline not showing**: ensure `statsmodels` is installed (it is included in `requirements.txt`).
- **Non‑numeric values**: the app coerces numerics; invalid values become `NaN`. Clean your data if needed.
