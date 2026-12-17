"""Capture crisp live screenshots of the 4-tab web dashboard on http://localhost:8098."""
from __future__ import annotations

import os
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_DIR = Path(__file__).resolve().parent.parent
FIG_DIR = BASE_DIR / "results" / "figures"
APP_URL = os.getenv("DASHBOARD_URL", "http://localhost:8098")


def _build_driver(width: int = 1440, height: int = 960) -> webdriver.Chrome:
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(f"--window-size={width},{height}")
    opts.add_argument("--force-device-scale-factor=2")
    opts.add_argument("--hide-scrollbars")
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if os.path.exists(chrome_path):
        opts.binary_location = chrome_path
    driver = webdriver.Chrome(options=opts)
    driver.set_window_size(width, height)
    return driver


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    driver = _build_driver(1440, 980)
    wait = WebDriverWait(driver, 20)
    try:
        driver.get(APP_URL)
        # Wait until KPI cards and tables populate
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#kpi-tab1 .kpi")) >= 4)
        wait.until(lambda d: "Online Retail" in d.page_source or "Hopkins" in d.page_source)
        time.sleep(1.5)

        # Tab 1: Statistical Diagnostics & EDA
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.4)
        p1 = FIG_DIR / "app_tab1_eda_diagnostics.png"
        driver.save_screenshot(str(p1))
        print("Saved:", p1)

        # Tab 2: 4-Model Clustering Explorer (wait for canvas scatter plot)
        driver.find_element(By.CSS_SELECTOR, '.tab-btn[data-tab="tab2"]').click()
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#cluster-legend .legend-item")) >= 2)
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#model-comp-table table tbody tr")) >= 4)
        time.sleep(1.0)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.4)
        p2 = FIG_DIR / "app_tab2_clustering_explorer.png"
        driver.save_screenshot(str(p2))
        print("Saved:", p2)

        # Tab 3: Post-Hoc Inference, Personas & Live Segment Predictor
        driver.find_element(By.CSS_SELECTOR, '.tab-btn[data-tab="tab3"]').click()
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#kruskal-table-wrap table tbody tr")) >= 4)
        # Submit the Live Customer Segment Simulator so real prediction banner is shown
        driver.find_element(By.CSS_SELECTOR, '#predict-form button[type="submit"]').click()
        wait.until(lambda d: "Prediksi Klaster:" in d.find_element(By.ID, "predict-result").text)
        time.sleep(0.8)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.4)
        p3 = FIG_DIR / "app_tab3_posthoc_predictor.png"
        driver.save_screenshot(str(p3))
        print("Saved:", p3)

        # Tab 4: Big Data Scalability & System Telemetry
        driver.find_element(By.CSS_SELECTOR, '.tab-btn[data-tab="tab4"]').click()
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "#scalability-table-wrap table tbody tr")) >= 3)
        driver.find_element(By.ID, "btn-cache-test").click()
        wait.until(lambda d: "X-Cache=HIT" in d.find_element(By.ID, "telemetry-log").text)
        time.sleep(0.8)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(0.4)
        p4 = FIG_DIR / "app_tab4_scalability_telemetry.png"
        driver.save_screenshot(str(p4))
        print("Saved:", p4)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
