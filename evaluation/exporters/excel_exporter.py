import os
import logging


def write_excel_from_csvs(out_dir: str, results_csv: str = "results.csv", metrics_csv: str = "metrics.csv"):
    """Attempt to combine CSVs into a single Excel workbook.

    If pandas/openpyxl are not installed, this will log a warning and skip.
    """
    try:
        import pandas as pd
    except Exception:
        logging.warning("pandas not available — skipping Excel export. To enable, install pandas and openpyxl.")
        return False

    results_path = os.path.join(out_dir, results_csv)
    metrics_path = os.path.join(out_dir, metrics_csv)
    if not os.path.exists(results_path):
        logging.warning("results.csv not found — skipping Excel export.")
        return False

    # read CSVs
    df_results = pd.read_csv(results_path)
    df_metrics = pd.read_csv(metrics_path) if os.path.exists(metrics_path) else None

    out_xlsx = os.path.join(out_dir, "evaluation_results.xlsx")
    with pd.ExcelWriter(out_xlsx, engine="openpyxl") as writer:
        df_results.to_excel(writer, index=False, sheet_name="runs")
        if df_metrics is not None:
            df_metrics.to_excel(writer, index=False, sheet_name="metrics")

    logging.info(f"Wrote Excel workbook: {out_xlsx}")
    return True
