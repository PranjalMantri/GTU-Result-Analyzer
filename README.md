# Student Result Analyzer

A native desktop application for analyzing university student result files.
Built with Python 3.11+, PySide6, pandas, and openpyxl.

---

## Project Structure

```
result_analyzer/
│
├── main.py                         Entry point
│
├── app/
│   ├── __init__.py
│   │
│   ├── ui/                         GUI layer (PySide6 only)
│   │   ├── __init__.py
│   │   ├── main_window.py          Top-level window & pipeline glue
│   │   ├── file_selector.py        File-picker widget
│   │   ├── analysis_selector.py    Analysis dropdown widget
│   │   └── results_view.py         Read-only result table widget
│   │
│   ├── analysis/                   Analysis logic (no PySide6)
│   │   ├── __init__.py             Plugin registry – add one import here per new analysis
│   │   ├── base.py                 Analysis / AnalysisResult ABC + registry
│   │   └── department_result.py    Department-wise Result analysis
│   │
│   ├── data/                       File I/O & validation (no GUI)
│   │   ├── __init__.py
│   │   ├── loader.py               Multi-format file loader
│   │   ├── validator.py            Column presence & RESULT sanity checks
│   │   └── models.py               LoadResult / ValidationResult dataclasses
│   │
│   ├── export/                     Export layer (no GUI, no pandas logic)
│   │   ├── __init__.py
│   │   └── excel.py                AnalysisResult → styled .xlsx
│   │
│   └── utils/                      Shared utilities
│       ├── __init__.py
│       ├── constants.py            Column names, result values, field patterns
│       ├── errors.py               Application exception hierarchy
│       └── logging_config.py       Root logger setup
│
├── tests/
│   ├── __init__.py
│   ├── test_department_result.py   Analysis unit tests
│   └── test_validator.py           Validation unit tests
│
├── requirements.txt
└── README.md
```

---

## Setup

```bash
pip install -r requirements.txt
```

---

## Running

```bash
python main.py
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Supported Input Formats

| Extension | Actual format detected |
|-----------|------------------------|
| `.xls`    | HTML table (ERP export) or binary OLE2 |
| `.xlsx`   | OOXML (zip-based) |
| `.htm` / `.html` | HTML table |
| `.csv`    | Comma-separated values |

The loader inspects file **content** (magic bytes / HTML sniffing), not just the extension, to handle the common ERP pattern of exporting an HTML table with a `.xls` extension.

---

## Adding a New Analysis

1. Create `app/analysis/your_analysis.py` implementing `Analysis`.
2. Decorate the class with `@register_analysis`.
3. Add one import line to `app/analysis/__init__.py`.

That's all. No changes required anywhere else.

```python
# app/analysis/your_analysis.py
from app.analysis.base import Analysis, AnalysisResult, register_analysis

@register_analysis
class YourAnalysis(Analysis):
    name = "Your Analysis Name"
    required_columns = ["BR_NAME", ...]
    requires_department = False   # or True for department-scoped analyses

    def run(self, data, options=None) -> AnalysisResult:
        ...
```

---

## Architecture: Data Flow

```
Input File
    ↓  app.data.loader.load_result_file()
LoadResult (DataFrame)
    ↓  app.data.validator.validate_required_columns()
Validated DataFrame
    ↓  analysis.run(df)
AnalysisResult (columns + rows, no pandas/Qt)
    ↓  app.ui.results_view.ResultsView.show_result()   (GUI display)
    ↓  app.export.excel.export_to_excel()              (Excel export)
```

The analysis layer has **no dependency** on PySide6.
The GUI layer has **no pandas/aggregation logic**.
Tests can call `analysis.run()` directly without a running Qt application.
